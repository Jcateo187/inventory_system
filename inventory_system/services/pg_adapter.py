"""Supabase PostgreSQL Compatibility Adapter with Thread-Safe Connection Pooling.

Allows ReflexStock's SQL service layer (`sqlite_client.py`) and `/api/health` probe
to run transparently on **Supabase PostgreSQL** (when `DATABASE_URL` / `SUPABASE_DB_URL`
is configured) while keeping local **SQLite (`reflex.db`)** as a zero-config fallback.
"""

from __future__ import annotations

import os
import queue
import re
import threading
import time
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

try:
    import psycopg
    from psycopg.pq import TransactionStatus
    from psycopg.rows import dict_row

    HAS_PSYCOPG = True
    PG_INTEGRITY_ERRORS: tuple[type[BaseException], ...] = (psycopg.IntegrityError,)
except ImportError:  # pragma: no cover - fallback when psycopg is not installed
    psycopg = None  # type: ignore[assignment]
    TransactionStatus = None  # type: ignore[assignment]
    dict_row = None  # type: ignore[assignment]
    HAS_PSYCOPG = False
    PG_INTEGRITY_ERRORS = ()

_ENV_LOADED = False
_ENV_LOCK = threading.Lock()
_POOL_LOCK = threading.Lock()
_POOLS: dict[str, queue.LifoQueue[Any]] = {}
_POOL_MAX_SIZE = 4

_TABLES_WITH_SERIAL_ID = {
    "users",
    "inventory_items",
    "stock_movements",
    "orders",
    "order_items",
    "user_cart_items",
}

_INSERT_TABLE_RE = re.compile(
    r"^\s*INSERT\s+(?:OR\s+IGNORE\s+)?INTO\s+([a-zA-Z_][a-zA-Z0-9_]*)\b",
    re.IGNORECASE,
)


def load_local_dotenv() -> None:
    """Load key=value pairs from project-root `.env` without overriding existing OS env vars."""
    global _ENV_LOADED
    if _ENV_LOADED:
        return
    with _ENV_LOCK:
        if _ENV_LOADED:
            return
        env_path = Path(__file__).resolve().parents[2] / ".env"
        if env_path.is_file():
            try:
                for raw_line in env_path.read_text(encoding="utf-8").splitlines():
                    line = raw_line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, val = line.split("=", 1)
                    key = key.strip()
                    val = val.strip().strip('"').strip("'")
                    if key and key not in os.environ:
                        os.environ[key] = val
            except OSError:
                pass
        _ENV_LOADED = True


def _normalize_postgres_dsn(raw: str) -> str:
    dsn = raw.strip()
    if dsn.startswith("postgres://"):
        dsn = "postgresql://" + dsn[len("postgres://") :]
    if not dsn.startswith("postgresql://"):
        return ""
    parts = urlsplit(dsn)
    params = dict(parse_qsl(parts.query, keep_blank_values=True))
    host_l = (parts.hostname or "").lower()
    if ("supabase.co" in host_l or "supabase.com" in host_l) and "sslmode" not in params:
        params["sslmode"] = "require"
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(params), parts.fragment))


def get_postgres_dsn() -> str:
    """Return normalized PostgreSQL DSN when configured via DATABASE_URL or SUPABASE_DB_URL."""
    load_local_dotenv()
    raw = (os.getenv("DATABASE_URL") or os.getenv("SUPABASE_DB_URL") or "").strip()
    if not raw:
        return ""
    return _normalize_postgres_dsn(raw)


def is_postgres_enabled() -> bool:
    return bool(get_postgres_dsn()) and HAS_PSYCOPG


class HybridRow(dict):
    """Drop-in row mapping supporting both `row['column']` and `row[0]` access like `sqlite3.Row`."""

    def __init__(self, data: dict[str, Any]) -> None:
        super().__init__(data)
        self._values = list(data.values())

    def __getitem__(self, key: Any) -> Any:
        if isinstance(key, int):
            return self._values[key]
        return super().__getitem__(key)


def _replace_qmark_placeholders(sql: str) -> str:
    """Convert SQLite `?` placeholders outside string literals to psycopg `%s`."""
    out: list[str] = []
    in_single = False
    i = 0
    n = len(sql)
    while i < n:
        ch = sql[i]
        if ch == "'":
            if in_single and i + 1 < n and sql[i + 1] == "'":
                out.append("''")
                i += 2
                continue
            in_single = not in_single
            out.append(ch)
        elif not in_single and ch == "?":
            out.append("%s")
        elif ch == "%":
            out.append("%%")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def _split_sql_statements(script: str) -> list[str]:
    """Split a multi-statement SQL script on semicolons outside string literals."""
    stmts: list[str] = []
    buf: list[str] = []
    in_single = False
    i = 0
    n = len(script)
    while i < n:
        ch = script[i]
        if ch == "'":
            if in_single and i + 1 < n and script[i + 1] == "'":
                buf.append("''")
                i += 2
                continue
            in_single = not in_single
            buf.append(ch)
        elif not in_single and ch == ";":
            stmt = "".join(buf).strip()
            if stmt:
                stmts.append(stmt)
            buf = []
        else:
            buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        stmts.append(tail)
    return stmts


def _rewrite_sql_for_postgres(sql: str) -> tuple[str, bool]:
    """Translate SQLite syntax idioms into PostgreSQL 17 SQL; returns `(sql, returning_id)`."""
    text = sql.strip()
    upper = text.upper()

    # DDL: INTEGER PRIMARY KEY AUTOINCREMENT -> SERIAL PRIMARY KEY
    text = re.sub(
        r"\bINTEGER\s+PRIMARY\s+KEY\s+AUTOINCREMENT\b",
        "SERIAL PRIMARY KEY",
        text,
        flags=re.IGNORECASE,
    )

    # INSERT OR REPLACE INTO app_settings (...)
    if upper.startswith("INSERT OR REPLACE INTO APP_SETTINGS"):
        text = re.sub(
            r"^\s*INSERT\s+OR\s+REPLACE\s+INTO\s+",
            "INSERT INTO ",
            text,
            flags=re.IGNORECASE,
        )
        text = (
            text.rstrip(";")
            + " ON CONFLICT (setting_key) DO UPDATE SET "
            "setting_value = EXCLUDED.setting_value, updated_at = EXCLUDED.updated_at"
        )
        return _replace_qmark_placeholders(text), False

    # INSERT OR IGNORE INTO ...
    is_or_ignore = bool(re.match(r"^\s*INSERT\s+OR\s+IGNORE\s+INTO\b", text, flags=re.IGNORECASE))
    if is_or_ignore:
        text = re.sub(
            r"^\s*INSERT\s+OR\s+IGNORE\s+INTO\s+",
            "INSERT INTO ",
            text,
            flags=re.IGNORECASE,
        )
        if "ON CONFLICT" not in text.upper():
            text = text.rstrip(";") + " ON CONFLICT DO NOTHING"

    # Append RETURNING id for INSERTs into SERIAL id tables so cur.lastrowid works
    # (PostgreSQL supports `ON CONFLICT DO NOTHING RETURNING id`, returning None on conflict)
    wants_returning_id = False
    m = _INSERT_TABLE_RE.match(sql)
    if m and "RETURNING" not in text.upper():
        tbl = m.group(1).lower()
        if tbl in _TABLES_WITH_SERIAL_ID:
            text = text.rstrip(";") + " RETURNING id"
            wants_returning_id = True

    return _replace_qmark_placeholders(text), wants_returning_id


class _StaticCursor:
    """Minimal cursor returned for intercepted SQLite virtual statements (PRAGMA, last_insert_rowid)."""

    def __init__(self, rows: list[HybridRow] | None = None, lastrowid: int = 0) -> None:
        self._rows = rows or []
        self._idx = 0
        self.rowcount = len(self._rows)
        self.lastrowid = lastrowid

    def fetchone(self) -> HybridRow | None:
        if self._idx < len(self._rows):
            row = self._rows[self._idx]
            self._idx += 1
            return row
        return None

    def fetchall(self) -> list[HybridRow]:
        rem = self._rows[self._idx :]
        self._idx = len(self._rows)
        return rem


class _PostgresCursorWrapper:
    """Wraps a psycopg cursor to match sqlite3.Cursor's fetchone/fetchall/rowcount/lastrowid API."""

    def __init__(self, raw_cur: Any, lastrowid: int = 0) -> None:
        self._cur = raw_cur
        self.lastrowid = lastrowid
        self.rowcount = int(raw_cur.rowcount if raw_cur.rowcount is not None else -1)

    def fetchone(self) -> HybridRow | None:
        row = self._cur.fetchone()
        return HybridRow(row) if isinstance(row, dict) else row

    def fetchall(self) -> list[HybridRow]:
        rows = self._cur.fetchall()
        return [HybridRow(r) if isinstance(r, dict) else r for r in rows]


def _get_pool(dsn: str) -> queue.LifoQueue[Any]:
    with _POOL_LOCK:
        pool = _POOLS.get(dsn)
        if pool is None:
            pool = queue.LifoQueue(maxsize=_POOL_MAX_SIZE)
            _POOLS[dsn] = pool
        return pool


def _acquire_raw_pg_conn(dsn: str) -> Any:
    if not HAS_PSYCOPG or psycopg is None:
        raise RuntimeError("psycopg is required for Supabase PostgreSQL connections.")
    pool = _get_pool(dsn)
    while True:
        try:
            raw, last_used = pool.get_nowait()
        except queue.Empty:
            return psycopg.connect(
                dsn,
                row_factory=dict_row,
                connect_timeout=10,
                autocommit=False,
            )
        if not raw.closed:
            try:
                if raw.info.transaction_status != TransactionStatus.IDLE:
                    raw.rollback()
                # Only issue a network ping if idle > 30s to keep remote pooler latency minimal
                if (time.monotonic() - last_used) > 30.0:
                    raw.execute("SELECT 1").fetchone()
                    raw.rollback()
                return raw
            except Exception:
                try:
                    raw.close()
                except Exception:
                    pass
                continue


def _release_raw_pg_conn(dsn: str, raw: Any) -> None:
    if raw is None:
        return
    try:
        if raw.closed:
            return
        if raw.info.transaction_status != TransactionStatus.IDLE:
            raw.rollback()
        pool = _get_pool(dsn)
        pool.put_nowait((raw, time.monotonic()))
    except Exception:
        try:
            raw.close()
        except Exception:
            pass


class PostgresConnWrapper:
    """Drop-in sqlite3.Connection-compatible wrapper over pooled Supabase PostgreSQL connections."""

    is_postgres: bool = True

    def __init__(self, dsn: str) -> None:
        self._dsn = dsn
        self._raw = _acquire_raw_pg_conn(dsn)
        self._last_insert_id: int = 0
        self._released = False

    def execute(self, sql: str, params: tuple[Any, ...] | list[Any] = ()) -> Any:
        stripped = sql.strip()
        upper = stripped.upper()

        # Intercept SQLite-only pragmas and transaction keywords
        if upper.startswith("PRAGMA ") or upper in ("BEGIN IMMEDIATE", "BEGIN IMMEDIATE;"):
            return _StaticCursor()

        if "SELECT LAST_INSERT_ROWID()" in upper:
            return _StaticCursor(
                rows=[HybridRow({"id": self._last_insert_id})],
                lastrowid=self._last_insert_id,
            )

        pg_sql, wants_returning_id = _rewrite_sql_for_postgres(stripped)
        cur = self._raw.execute(pg_sql, tuple(params) if params else None)
        lastrowid = 0
        if wants_returning_id:
            row = cur.fetchone()
            if row is not None:
                val = row["id"] if isinstance(row, dict) else row[0]
                lastrowid = int(val or 0)
                self._last_insert_id = lastrowid
        return _PostgresCursorWrapper(cur, lastrowid=lastrowid)

    def executescript(self, script: str) -> None:
        for stmt in _split_sql_statements(script):
            self.execute(stmt)

    def commit(self) -> None:
        self._raw.commit()

    def rollback(self) -> None:
        if not self._raw.closed:
            self._raw.rollback()

    def close(self) -> None:
        if self._released:
            return
        self._released = True
        _release_raw_pg_conn(self._dsn, self._raw)
        self._raw = None


def open_postgres_conn(dsn: str | None = None) -> PostgresConnWrapper:
    target = _normalize_postgres_dsn(dsn) if dsn else get_postgres_dsn()
    if not target:
        raise RuntimeError("No Supabase PostgreSQL DATABASE_URL configured.")
    return PostgresConnWrapper(target)


def pg_table_exists(conn: PostgresConnWrapper, table_name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM information_schema.tables WHERE table_schema = 'public' AND table_name = ?",
        (table_name,),
    ).fetchone()
    return row is not None


def pg_column_exists(conn: PostgresConnWrapper, table_name: str, column_name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM information_schema.columns WHERE table_schema = 'public' AND table_name = ? AND column_name = ?",
        (table_name, column_name),
    ).fetchone()
    return row is not None


_HEALTH_CACHE_LOCK = threading.Lock()
_HEALTH_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}
_HEALTH_CACHE_TTL_SEC = 10.0


def probe_postgres_health(dsn: str) -> dict[str, Any]:
    """Single-round-trip health check probe for `/api/health` against Supabase PostgreSQL."""
    now_mono = time.monotonic()
    with _HEALTH_CACHE_LOCK:
        cached = _HEALTH_CACHE.get(dsn)
        if cached and (now_mono - cached[0]) < _HEALTH_CACHE_TTL_SEC:
            return dict(cached[1])

    t0 = time.perf_counter()
    conn: PostgresConnWrapper | None = None
    try:
        conn = open_postgres_conn(dsn)
        row = conn.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM inventory_items) AS skus,
                (SELECT COUNT(*) FROM orders) AS orders,
                (SELECT COUNT(*) FROM stock_movements) AS movements
            """
        ).fetchone()
        conn.commit()
        result = {
            "engine": "supabase_postgresql",
            "connected": True,
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "skus": int(row["skus"]) if row else 0,
            "orders": int(row["orders"]) if row else 0,
            "movements": int(row["movements"]) if row else 0,
        }
        with _HEALTH_CACHE_LOCK:
            _HEALTH_CACHE[dsn] = (time.monotonic(), dict(result))
        return result
    except Exception as exc:
        return {
            "engine": "supabase_postgresql",
            "connected": False,
            "error": str(exc),
        }
    finally:
        if conn is not None:
            conn.close()
