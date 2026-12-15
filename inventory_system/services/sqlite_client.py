"""Local SQLite Service Layer (`reflex.db`) for ReflexStock B2B Wholesale & Warehouse Order System.

Handles schema setup, idempotent migrations, B2B catalog seeding (with supplier & warehouse bin codes),
Authentication, Session Token persistence, Inventory CRUD + Archive + Trash Bin,
Stock Movement & Adjustment Audit Log (`stock_movements`), Live Draft POs, Admin PIN settings,
and Atomic Purchase Order (`PO-`) Checkout & Fulfillment Lifecycle transitions.
"""

from __future__ import annotations

import datetime
import os
import re
import secrets
import sqlite3
import threading
from pathlib import Path
from typing import Any

from inventory_system.models import (
    ActiveCartSummary,
    CartItem,
    InventoryItem,
    OrderRecord,
    SessionRecord,
    StockMovementRecord,
    UserRecord,
)
from inventory_system.services.pg_adapter import (
    PG_INTEGRITY_ERRORS,
    PostgresConnWrapper,
    get_postgres_dsn,
    is_postgres_enabled,
    open_postgres_conn,
    pg_column_exists,
    pg_table_exists,
)
from inventory_system.services.security import (
    hash_password_secure,
    needs_password_rehash,
    sanitize_login_identifier,
    verify_password_secure,
)

B2B_PAYMENT_TERMS: list[str] = [
    "Net-30 Invoice",
    "Bank Transfer",
    "Cash on Delivery (COD)",
]

STOCK_ADJUSTMENT_REASONS: list[str] = [
    "Restock Delivery",
    "Damage / Shrinkage",
    "Customer Return",
    "Cycle Count Correction",
    "Internal Transfer",
    "Supplier Recall",
]

DEFAULT_CATEGORY_IMAGES: dict[str, str] = {
    "Ergonomics": "https://images.unsplash.com/photo-1580480055273-228ff5388ef8?auto=format&fit=crop&w=600&q=80",
    "Lighting": "https://images.unsplash.com/photo-1507473885765-e6ed057f782c?auto=format&fit=crop&w=600&q=80",
    "Stationery": "https://images.unsplash.com/photo-1517842645767-c639042777db?auto=format&fit=crop&w=600&q=80",
    "Organization": "https://images.unsplash.com/photo-1497215842964-222b430dc094?auto=format&fit=crop&w=600&q=80",
    "Breakroom": "https://images.unsplash.com/photo-1514432324607-a09d9b4aefdd?auto=format&fit=crop&w=600&q=80",
}
FALLBACK_IMAGE_URL = "https://images.unsplash.com/photo-1497366216548-37526070297c?auto=format&fit=crop&w=600&q=80"

_DEFAULT_ROOT_DB = Path(__file__).resolve().parents[2] / "reflex.db"
_DB_LOCK = threading.RLock()
_INITIALIZED_DBS: set[str] = set()
_TRASH_PREFIX = "[TRASH] "

_DEFAULT_ADMIN_PIN = os.getenv("ADMIN_SIGNUP_PIN", "12345").strip() or "12345"

# ReflexStock B2B Wholesale Warehouse catalog:
# (sku, name, category, supplier_name, warehouse_bin, unit_of_measure, description, image_url, price, stock, low_th, over_th, active)
SEED_INVENTORY_ITEMS: list[tuple[str, str, str, str, str, str, str, str, float, int, int, int, bool]] = [
    (
        "ERG-1001",
        "AeroMesh Pro Ergonomic Office Chair",
        "Ergonomics",
        "ErgoCraft Industrial",
        "A1-01",
        "Unit",
        "Commercial-grade lumbar support, breathable mesh, 4D adjustable armrests, synchronized tilt lock.",
        "https://images.unsplash.com/photo-1580480055273-228ff5388ef8?auto=format&fit=crop&w=600&q=80",
        14990.00,
        16,
        5,
        35,
        True,
    ),
    (
        "ERG-1002",
        "Dual-Motor Bamboo Standing Desk 150cm",
        "Ergonomics",
        "TimberDesk Works",
        "A1-04",
        "Unit",
        "Whisper-quiet dual motor sit-stand frame with 4 memory presets and 150cm laminated bamboo deck.",
        "https://images.unsplash.com/photo-1518455027359-f3f8164ba6bd?auto=format&fit=crop&w=600&q=80",
        22490.00,
        12,
        4,
        25,
        True,
    ),
    (
        "ERG-1003",
        "Articulated Gas-Spring Dual Monitor Arm",
        "Ergonomics",
        "ErgoCraft Industrial",
        "A2-02",
        "Set",
        "Heavy-duty anodized aluminum VESA mount supporting dual 32-inch displays with concealed cable channel.",
        "https://images.unsplash.com/photo-1593642632559-0c6d3fc62b89?auto=format&fit=crop&w=600&q=80",
        3890.00,
        4,
        5,
        30,
        True,
    ),
    (
        "LGT-2001",
        "HaloBar Architect LED Desk Lamp",
        "Lighting",
        "LumaArch Studio",
        "B1-01",
        "Unit",
        "CRI 95+ wide-beam studio desk lamp with stepless warm-to-cool color tuning and clamp base.",
        "https://images.unsplash.com/photo-1507473885765-e6ed057f782c?auto=format&fit=crop&w=600&q=80",
        4290.00,
        22,
        6,
        40,
        True,
    ),
    (
        "LGT-2002",
        "Nordic Matte Brass Reading Task Lamp",
        "Lighting",
        "LumaArch Studio",
        "B1-05",
        "Unit",
        "Weighted architectural spun-brass task lamp engineered for executive desks and meeting lounges.",
        "https://images.unsplash.com/photo-1513506003901-1e6a229e2d15?auto=format&fit=crop&w=600&q=80",
        2950.00,
        0,
        5,
        30,
        True,
    ),
    (
        "STN-3001",
        "A5 Dot-Grid Linen Hardcover Notebook Set (3-Pack)",
        "Stationery",
        "PaperMill Wholesale",
        "C1-01",
        "Pack",
        "120gsm acid-free ivory dot-grid paper, lay-flat Smyth-sewn binding, bulk corporate 3-pack.",
        "https://images.unsplash.com/photo-1517842645767-c639042777db?auto=format&fit=crop&w=600&q=80",
        1180.00,
        68,
        15,
        50,
        True,
    ),
    (
        "STN-3002",
        "Precision Machined Aluminum Gel Pen & Refill Kit",
        "Stationery",
        "PaperMill Wholesale",
        "C1-03",
        "Box",
        "Balanced CNC aluminum rollerball pen with 0.5mm quick-dry archival black refills (Box of 6).",
        "https://images.unsplash.com/photo-1583485088034-697b5bc54ccd?auto=format&fit=crop&w=600&q=80",
        850.00,
        32,
        10,
        45,
        True,
    ),
    (
        "STN-3003",
        "Vegan Leather Extended Desk Blotter Mat",
        "Stationery",
        "PaperMill Wholesale",
        "C2-02",
        "Unit",
        "Water-resistant 90x40cm matte pebble desk pad with stitched perimeter for workstation protection.",
        "https://images.unsplash.com/photo-1544716278-ca5e3f4abd8c?auto=format&fit=crop&w=600&q=80",
        1290.00,
        6,
        8,
        40,
        True,
    ),
    (
        "ORG-4001",
        "Walnut & Anodized Steel Dual-Tier Desk Shelf",
        "Organization",
        "TimberDesk Works",
        "D1-01",
        "Unit",
        "Solid American walnut monitor riser with recessed accessory tray and keyboard clearance.",
        "https://images.unsplash.com/photo-1497215842964-222b430dc094?auto=format&fit=crop&w=600&q=80",
        4750.00,
        14,
        5,
        30,
        True,
    ),
    (
        "ORG-4002",
        "Under-Desk Magnetic Cable Management Tray",
        "Organization",
        "RackForm Systems",
        "D1-04",
        "Set",
        "Powder-coated steel cable raceway with concealed power-strip cradle and magnetic leg channels.",
        "https://images.unsplash.com/photo-1497366216548-37526070297c?auto=format&fit=crop&w=600&q=80",
        1450.00,
        55,
        10,
        50,
        True,
    ),
    (
        "BRK-5001",
        "Matte Ceramic Pour-Over Gooseneck Kettle (0.9L)",
        "Breakroom",
        "BrewTech Supply",
        "E1-01",
        "Unit",
        "Precision temperature-hold studio kettle built for office coffee bars and client pantry stations.",
        "https://images.unsplash.com/photo-1514432324607-a09d9b4aefdd?auto=format&fit=crop&w=600&q=80",
        3490.00,
        18,
        5,
        35,
        True,
    ),
    (
        "BRK-5002",
        "Double-Wall Insulated Studio Commuter Tumbler",
        "Breakroom",
        "BrewTech Supply",
        "E1-03",
        "Unit",
        "Ceramic-lined 16oz spill-proof insulated tumbler for team welcome kits and corporate pantries.",
        "https://images.unsplash.com/photo-1577937927133-66ef06acdf18?auto=format&fit=crop&w=600&q=80",
        980.00,
        27,
        10,
        45,
        True,
    ),
]


def _get_db_path() -> str:
    if os.getenv("FORCE_SQLITE", "").strip() != "1" and is_postgres_enabled():
        return get_postgres_dsn()
    override = (os.getenv("INVENTORY_DB_PATH") or os.getenv("REFLEX_DB_PATH") or "").strip()
    if override:
        Path(override).parent.mkdir(parents=True, exist_ok=True)
        return override
    return str(_DEFAULT_ROOT_DB)


def _open_conn(db_path: str | None = None) -> sqlite3.Connection | PostgresConnWrapper:
    path = db_path or _get_db_path()
    if path.startswith("postgresql://") or path.startswith("postgres://"):
        return open_postgres_conn(path)
    conn = sqlite3.connect(path, timeout=15.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


def _table_exists(conn: sqlite3.Connection | PostgresConnWrapper, table_name: str) -> bool:
    if getattr(conn, "is_postgres", False):
        return pg_table_exists(conn, table_name)  # type: ignore[arg-type]
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table_name,)
    ).fetchone()
    return row is not None


def _column_exists(
    conn: sqlite3.Connection | PostgresConnWrapper, table_name: str, column_name: str
) -> bool:
    if getattr(conn, "is_postgres", False):
        return pg_column_exists(conn, table_name, column_name)  # type: ignore[arg-type]
    rows = conn.execute(f"PRAGMA table_info({table_name})").fetchall()
    return any(str(r["name"]) == column_name for r in rows)


def _normalize_payment_method(raw_method: str) -> str:
    clean = (raw_method or "").strip()
    if clean in B2B_PAYMENT_TERMS:
        return clean
    low = clean.lower()
    if "net" in low or "invoice" in low:
        return "Net-30 Invoice"
    if "bank" in low or "wire" in low or "transfer" in low:
        return "Bank Transfer"
    if "cod" in low or "cash" in low:
        return "Cash on Delivery (COD)"
    return "Net-30 Invoice"


def _insert_stock_movement(
    conn: sqlite3.Connection,
    *,
    item_id: int | None,
    sku: str,
    item_name: str,
    movement_type: str,
    quantity_delta: int,
    previous_stock: int,
    new_stock: int,
    reason: str,
    reference_code: str = "",
    actor_name: str = "system",
    notes: str = "",
    created_at: str | None = None,
) -> None:
    ts = created_at or datetime.datetime.now(datetime.timezone.utc).isoformat()
    m_type = movement_type if movement_type in ("IN", "OUT", "ADJUST") else (
        "IN" if quantity_delta > 0 else ("OUT" if quantity_delta < 0 else "ADJUST")
    )
    conn.execute(
        """
        INSERT INTO stock_movements
            (item_id, sku, item_name, movement_type, quantity_delta,
             previous_stock, new_stock, reason, reference_code, actor_name, notes, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            item_id,
            sku,
            item_name,
            m_type,
            int(quantity_delta),
            int(previous_stock),
            int(new_stock),
            reason.strip() or "Manual Adjustment",
            reference_code.strip(),
            actor_name.strip() or "system",
            notes.strip(),
            ts,
        ),
    )


def _parse_legacy_order_items(summary: str, total_amount: float) -> list[tuple[str, int, float]]:
    parts = [p.strip() for p in (summary or "").split(",") if p.strip()]
    parsed: list[tuple[str, int]] = []
    for part in parts:
        m = re.match(r"^(.*)\s+\(x(\d+)\)$", part)
        if m:
            parsed.append((m.group(1).strip(), max(1, int(m.group(2)))))
        else:
            parsed.append((part, 1))
    if not parsed:
        return [("Legacy Order Item", 1, round(total_amount, 2))]

    total_qty = sum(q for _, q in parsed)
    out: list[tuple[str, int, float]] = []
    allocated = 0.0
    for idx, (name, qty) in enumerate(parsed):
        if idx == len(parsed) - 1:
            sub = round(max(0.0, total_amount - allocated), 2)
        else:
            sub = round(total_amount * (qty / max(1, total_qty)), 2)
            allocated += sub
        out.append((name, qty, sub))
    return out


def ensure_db_seeded() -> None:
    """Create ReflexStock B2B SQLite tables, migrate missing columns, and seed defaults."""
    db_path = _get_db_path()
    if db_path in _INITIALIZED_DBS:
        return

    with _DB_LOCK:
        if db_path in _INITIALIZED_DBS:
            return

        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
        conn = _open_conn(db_path)
        try:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL,
                    email TEXT NOT NULL,
                    full_name TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'user',
                    is_active INTEGER NOT NULL DEFAULT 1,
                    delivery_location TEXT NOT NULL DEFAULT '',
                    payment_method TEXT NOT NULL DEFAULT 'Net-30 Invoice',
                    onboarding_completed INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );
                CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username_lower
                    ON users (LOWER(username));
                CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email_lower
                    ON users (LOWER(email));

                CREATE TABLE IF NOT EXISTS sessions (
                    token TEXT PRIMARY KEY,
                    user_id INTEGER NOT NULL,
                    username TEXT NOT NULL,
                    full_name TEXT NOT NULL,
                    role TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions(user_id);

                CREATE TABLE IF NOT EXISTS inventory_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sku TEXT NOT NULL UNIQUE,
                    name TEXT NOT NULL,
                    category TEXT NOT NULL DEFAULT 'Ergonomics',
                    supplier_name TEXT NOT NULL DEFAULT 'General Wholesale',
                    warehouse_bin TEXT NOT NULL DEFAULT 'A1-01',
                    unit_of_measure TEXT NOT NULL DEFAULT 'Unit',
                    description TEXT NOT NULL DEFAULT '',
                    image_url TEXT NOT NULL DEFAULT '',
                    price REAL NOT NULL DEFAULT 0.0,
                    stock INTEGER NOT NULL DEFAULT 0,
                    low_stock_threshold INTEGER NOT NULL DEFAULT 10,
                    over_stock_threshold INTEGER NOT NULL DEFAULT 50,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    deleted_at TEXT DEFAULT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS stock_movements (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    item_id INTEGER DEFAULT NULL,
                    sku TEXT NOT NULL,
                    item_name TEXT NOT NULL,
                    movement_type TEXT NOT NULL,
                    quantity_delta INTEGER NOT NULL,
                    previous_stock INTEGER NOT NULL,
                    new_stock INTEGER NOT NULL,
                    reason TEXT NOT NULL,
                    reference_code TEXT NOT NULL DEFAULT '',
                    actor_name TEXT NOT NULL DEFAULT 'system',
                    notes TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (item_id) REFERENCES inventory_items(id) ON DELETE SET NULL
                );
                CREATE INDEX IF NOT EXISTS idx_stock_movements_item_id ON stock_movements(item_id);

                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_number TEXT NOT NULL UNIQUE,
                    user_id INTEGER NOT NULL,
                    customer_name TEXT NOT NULL,
                    customer_email TEXT NOT NULL,
                    total_items INTEGER NOT NULL DEFAULT 0,
                    total_amount REAL NOT NULL DEFAULT 0.0,
                    status TEXT NOT NULL DEFAULT 'Pending',
                    delivery_location TEXT NOT NULL DEFAULT '',
                    payment_method TEXT NOT NULL DEFAULT 'Net-30 Invoice',
                    notes TEXT NOT NULL DEFAULT '',
                    deleted_at TEXT DEFAULT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_orders_user_id ON orders(user_id);

                CREATE TABLE IF NOT EXISTS order_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id INTEGER NOT NULL,
                    item_id INTEGER DEFAULT NULL,
                    item_name TEXT NOT NULL,
                    sku TEXT NOT NULL,
                    unit_price REAL NOT NULL,
                    quantity INTEGER NOT NULL,
                    subtotal REAL NOT NULL,
                    FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
                    FOREIGN KEY (item_id) REFERENCES inventory_items(id) ON DELETE SET NULL
                );
                CREATE INDEX IF NOT EXISTS idx_order_items_order_id ON order_items(order_id);

                CREATE TABLE IF NOT EXISTS user_cart_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    item_id INTEGER NOT NULL,
                    quantity INTEGER NOT NULL CHECK(quantity > 0),
                    updated_at TEXT NOT NULL,
                    UNIQUE (user_id, item_id),
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    FOREIGN KEY (item_id) REFERENCES inventory_items(id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_user_cart_items_user_id ON user_cart_items(user_id);

                CREATE TABLE IF NOT EXISTS app_settings (
                    setting_key TEXT PRIMARY KEY,
                    setting_value TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                """
            )

            # Idempotent schema migration for pre-existing reflex.db files
            if not _column_exists(conn, "inventory_items", "supplier_name"):
                conn.execute(
                    "ALTER TABLE inventory_items ADD COLUMN supplier_name TEXT NOT NULL DEFAULT 'General Wholesale'"
                )
            if not _column_exists(conn, "inventory_items", "warehouse_bin"):
                conn.execute(
                    "ALTER TABLE inventory_items ADD COLUMN warehouse_bin TEXT NOT NULL DEFAULT 'A1-01'"
                )
            if not _column_exists(conn, "inventory_items", "unit_of_measure"):
                conn.execute(
                    "ALTER TABLE inventory_items ADD COLUMN unit_of_measure TEXT NOT NULL DEFAULT 'Unit'"
                )

            # Backfill supplier/bin/uom metadata on known seeded SKUs if still default
            seed_meta_by_sku = {
                row[0]: (row[3], row[4], row[5]) for row in SEED_INVENTORY_ITEMS
            }
            existing_inv = conn.execute(
                "SELECT id, sku, supplier_name, warehouse_bin, unit_of_measure FROM inventory_items"
            ).fetchall()
            for row in existing_inv:
                meta = seed_meta_by_sku.get(str(row["sku"]))
                if meta and (
                    str(row["supplier_name"]) == "General Wholesale"
                    or str(row["warehouse_bin"]) == "A1-01"
                ):
                    conn.execute(
                        """
                        UPDATE inventory_items
                        SET supplier_name = ?, warehouse_bin = ?, unit_of_measure = ?
                        WHERE id = ?
                        """,
                        (meta[0], meta[1], meta[2], int(row["id"])),
                    )

            conn.execute(
                """
                INSERT OR IGNORE INTO app_settings (setting_key, setting_value, updated_at)
                VALUES ('admin_signup_pin', ?, ?)
                """,
                (_DEFAULT_ADMIN_PIN, now_iso),
            )

            user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            if user_count == 0:
                if _table_exists(conn, "user"):
                    legacy_users = conn.execute(
                        "SELECT username, password_hash, role FROM user"
                    ).fetchall()
                    for lu in legacy_users:
                        uname = str(lu["username"]).strip().lower()
                        role = str(lu["role"]).strip().lower()
                        if role not in ("admin", "user"):
                            role = "user"
                        email = f"{uname}@reflexstock.io"
                        full_name = "ReflexStock Admin" if role == "admin" else f"{uname.title()} Buyer"
                        conn.execute(
                            """
                            INSERT OR IGNORE INTO users
                                (username, email, full_name, password_hash, role, is_active, delivery_location, payment_method, onboarding_completed, created_at)
                            VALUES (?, ?, ?, ?, ?, 1, '', 'Net-30 Invoice', 0, ?)
                            """,
                            (uname, email, full_name, str(lu["password_hash"]), role, now_iso),
                        )

                demo_users = [
                    ("admin", "admin@reflexstock.io", "ReflexStock Admin", "admin123", "admin"),
                    ("user", "user@reflexstock.io", "Procurement Buyer", "user123", "user"),
                    ("student", "student@reflexstock.io", "Studio Coordinator", "user123", "user"),
                    ("jane", "jane@reflexstock.io", "Jane Mercado", "jane123", "user"),
                ]
                for uname, email, full_name, raw_pw, role in demo_users:
                    exists = conn.execute(
                        "SELECT 1 FROM users WHERE LOWER(username)=LOWER(?) OR LOWER(email)=LOWER(?)",
                        (uname, email),
                    ).fetchone()
                    if not exists:
                        conn.execute(
                            """
                            INSERT INTO users
                                (username, email, full_name, password_hash, role, is_active, delivery_location, payment_method, onboarding_completed, created_at)
                            VALUES (?, ?, ?, ?, ?, 1, '', 'Net-30 Invoice', 0, ?)
                            """,
                            (uname, email, full_name, hash_password_secure(raw_pw), role, now_iso),
                        )

            inv_count = conn.execute("SELECT COUNT(*) FROM inventory_items").fetchone()[0]
            if inv_count == 0:
                for (
                    sku,
                    name,
                    cat,
                    supplier,
                    bin_loc,
                    uom,
                    desc,
                    img,
                    price,
                    stock,
                    low_th,
                    over_th,
                    active,
                ) in SEED_INVENTORY_ITEMS:
                    cur = conn.execute(
                        """
                        INSERT OR IGNORE INTO inventory_items
                            (sku, name, category, supplier_name, warehouse_bin, unit_of_measure,
                             description, image_url, price, stock,
                             low_stock_threshold, over_stock_threshold, is_active, deleted_at, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?)
                        """,
                        (
                            sku,
                            name,
                            cat,
                            supplier,
                            bin_loc,
                            uom,
                            desc,
                            img,
                            price,
                            stock,
                            low_th,
                            over_th,
                            1 if active else 0,
                            now_iso,
                            now_iso,
                        ),
                    )
                    iid = int(cur.lastrowid or 0)
                    if iid > 0 and stock > 0:
                        _insert_stock_movement(
                            conn,
                            item_id=iid,
                            sku=sku,
                            item_name=name,
                            movement_type="IN",
                            quantity_delta=stock,
                            previous_stock=0,
                            new_stock=stock,
                            reason="Initial Warehouse Intake",
                            reference_code=f"BIN-{bin_loc}",
                            actor_name="system",
                            notes=f"Seeded from supplier {supplier}",
                            created_at=now_iso,
                        )

            # Seed baseline audit entries if stock_movements table is brand new on an existing DB
            mov_count = conn.execute("SELECT COUNT(*) FROM stock_movements").fetchone()[0]
            if mov_count == 0:
                cur_items = conn.execute(
                    "SELECT id, sku, name, stock, supplier_name, warehouse_bin FROM inventory_items WHERE deleted_at IS NULL ORDER BY id ASC"
                ).fetchall()
                for ci in cur_items:
                    st = int(ci["stock"])
                    _insert_stock_movement(
                        conn,
                        item_id=int(ci["id"]),
                        sku=str(ci["sku"]),
                        item_name=str(ci["name"]),
                        movement_type="IN" if st > 0 else "ADJUST",
                        quantity_delta=st,
                        previous_stock=0,
                        new_stock=st,
                        reason="Opening Warehouse Balance",
                        reference_code=f"BIN-{ci['warehouse_bin']}",
                        actor_name="system",
                        notes=f"Supplier: {ci['supplier_name']}",
                        created_at=now_iso,
                    )

            ord_count = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
            if ord_count == 0 and _table_exists(conn, "order"):
                legacy_orders = conn.execute(
                    'SELECT id, username, items_summary, total_amount, status, created_at FROM "order" ORDER BY id ASC'
                ).fetchall()
                inv_rows = conn.execute("SELECT id, name, sku FROM inventory_items").fetchall()
                inv_by_name = {str(r["name"]).strip().lower(): r for r in inv_rows}
                fallback_user = conn.execute("SELECT id, email, full_name FROM users ORDER BY id ASC LIMIT 1").fetchone()

                for lo in legacy_orders:
                    u_row = conn.execute(
                        "SELECT id, email, full_name FROM users WHERE LOWER(username)=LOWER(?) LIMIT 1",
                        (str(lo["username"]),),
                    ).fetchone() or fallback_user
                    if not u_row:
                        continue
                    total_amt = float(lo["total_amount"])
                    parsed_lines = _parse_legacy_order_items(str(lo["items_summary"]), total_amt)
                    total_qty = sum(q for _, q, _ in parsed_lines)
                    order_number = f"PO-LEG-{int(lo['id']):04d}"
                    created_str = str(lo["created_at"] or now_iso)
                    if " " in created_str and "T" not in created_str:
                        created_str = created_str.replace(" ", "T") + "+08:00"
                    status_val = str(lo["status"] or "Completed")
                    if status_val not in ("Pending", "Processing", "Completed", "Cancelled"):
                        status_val = "Completed"

                    cur = conn.execute(
                        """
                        INSERT INTO orders
                            (order_number, user_id, customer_name, customer_email, total_items,
                             total_amount, status, delivery_location, payment_method, notes, deleted_at, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, 'Standard Receiving Bay', 'Net-30 Invoice', 'Migrated purchase order', NULL, ?)
                        """,
                        (
                            order_number,
                            int(u_row["id"]),
                            str(u_row["full_name"]),
                            str(u_row["email"]),
                            total_qty,
                            round(total_amt, 2),
                            status_val,
                            created_str,
                        ),
                    )
                    new_oid = int(cur.lastrowid or 0)
                    for item_name, qty, sub in parsed_lines:
                        matched = inv_by_name.get(item_name.lower())
                        unit_p = round(sub / max(1, qty), 2)
                        conn.execute(
                            """
                            INSERT INTO order_items
                                (order_id, item_id, item_name, sku, unit_price, quantity, subtotal)
                            VALUES (?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                new_oid,
                                int(matched["id"]) if matched else None,
                                item_name,
                                str(matched["sku"]) if matched else "LEGACY",
                                unit_p,
                                qty,
                                sub,
                            ),
                        )

            conn.commit()
            _INITIALIZED_DBS.add(db_path)
        finally:
            conn.close()


def reset_catalog_to_domain_seed() -> int:
    """Replace current inventory items with the B2B Wholesale Warehouse catalog and opening ledger entries."""
    ensure_db_seeded()
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
    with _DB_LOCK:
        conn = _get_conn()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            conn.execute("UPDATE order_items SET item_id = NULL")
            conn.execute("DELETE FROM user_cart_items")
            conn.execute("DELETE FROM stock_movements")
            conn.execute("DELETE FROM inventory_items")
            for (
                sku,
                name,
                cat,
                supplier,
                bin_loc,
                uom,
                desc,
                img,
                price,
                stock,
                low_th,
                over_th,
                active,
            ) in SEED_INVENTORY_ITEMS:
                cur = conn.execute(
                    """
                    INSERT INTO inventory_items
                        (sku, name, category, supplier_name, warehouse_bin, unit_of_measure,
                         description, image_url, price, stock,
                         low_stock_threshold, over_stock_threshold, is_active, deleted_at, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?)
                    """,
                    (
                        sku,
                        name,
                        cat,
                        supplier,
                        bin_loc,
                        uom,
                        desc,
                        img,
                        price,
                        stock,
                        low_th,
                        over_th,
                        1 if active else 0,
                        now_iso,
                        now_iso,
                    ),
                )
                iid = int(cur.lastrowid or 0)
                _insert_stock_movement(
                    conn,
                    item_id=iid,
                    sku=sku,
                    item_name=name,
                    movement_type="IN" if stock > 0 else "ADJUST",
                    quantity_delta=stock,
                    previous_stock=0,
                    new_stock=stock,
                    reason="Opening Warehouse Balance",
                    reference_code=f"BIN-{bin_loc}",
                    actor_name="admin",
                    notes=f"Supplier intake: {supplier}",
                    created_at=now_iso,
                )
            conn.commit()
            return conn.execute("SELECT COUNT(*) FROM inventory_items").fetchone()[0]
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


def _get_conn() -> sqlite3.Connection:
    ensure_db_seeded()
    return _open_conn()


def hash_password(password: str) -> str:
    """Hash passwords using PBKDF2-HMAC-SHA256 with a unique per-user cryptographic salt."""
    return hash_password_secure(password)


def compute_stock_tag(stock: int, low_threshold: int, over_threshold: int) -> tuple[str, str]:
    if stock <= 0:
        return ("Out of Stock", "red")
    if stock <= low_threshold:
        return ("Low Stock", "amber")
    if stock >= over_threshold:
        return ("Over-Stock", "indigo")
    return ("Optimal Stock", "grass")


def _format_order_timestamp(raw_iso: str) -> tuple[str, str, bool]:
    if not raw_iso:
        return "Just now", "Just now", True
    try:
        cleaned = raw_iso.strip().replace("Z", "+00:00")
        dt = datetime.datetime.fromisoformat(cleaned)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        local_dt = dt.astimezone()
        hour_12 = local_dt.strftime("%I").lstrip("0") or "12"
        fmt = f"{local_dt.strftime('%b %d, %Y')} • {hour_12}:{local_dt.strftime('%M %p')}"

        now_utc = datetime.datetime.now(datetime.timezone.utc)
        delta_sec = max(0, int((now_utc - dt.astimezone(datetime.timezone.utc)).total_seconds()))
        is_new = delta_sec < 900
        if delta_sec < 60:
            ago = "Just now"
        elif delta_sec < 3600:
            ago = f"{delta_sec // 60}m ago"
        elif delta_sec < 86400:
            ago = f"{delta_sec // 3600}h ago"
        elif delta_sec < 172800:
            ago = "Yesterday"
        elif delta_sec < 2592000:
            ago = f"{delta_sec // 86400}d ago"
        else:
            ago = local_dt.strftime("%b %d, %Y")
        return fmt, ago, is_new
    except Exception:
        fallback = raw_iso[:19].replace("T", " ")
        return fallback, fallback, False


def format_inventory_item(raw: dict[str, Any] | sqlite3.Row) -> InventoryItem:
    row = dict(raw)
    price = float(row.get("price", 0.0))
    orig_price = round(price * 1.15, 2)
    stock = int(row.get("stock", 0))
    low_th = int(row.get("low_stock_threshold", 10))
    over_th = int(row.get("over_stock_threshold", 50))
    raw_desc = str(row.get("description") or "")
    is_trashed = bool(row.get("deleted_at")) or raw_desc.startswith(_TRASH_PREFIX)
    clean_desc = raw_desc[len(_TRASH_PREFIX) :] if raw_desc.startswith(_TRASH_PREFIX) else raw_desc
    is_active = False if is_trashed else bool(row.get("is_active", True))
    category = str(row.get("category", "Ergonomics"))
    supplier = str(row.get("supplier_name") or "General Wholesale").strip() or "General Wholesale"
    bin_loc = str(row.get("warehouse_bin") or "A1-01").strip().upper() or "A1-01"
    uom = str(row.get("unit_of_measure") or "Unit").strip() or "Unit"
    raw_img = str(row.get("image_url") or "").strip()
    image_url = raw_img if raw_img else DEFAULT_CATEGORY_IMAGES.get(category, FALLBACK_IMAGE_URL)

    stock_tag, stock_color = compute_stock_tag(stock, low_th, over_th)
    updated_raw = str(row.get("updated_at", ""))
    created_raw = str(row.get("created_at") or updated_raw)
    updated_fmt = updated_raw[:19].replace("T", " ") if updated_raw else "Just now"

    return InventoryItem(
        id=int(row.get("id", 0)),
        sku=str(row.get("sku", "")),
        name=str(row.get("name", "")),
        category=category,
        supplier_name=supplier,
        warehouse_bin=bin_loc,
        unit_of_measure=uom,
        description=clean_desc,
        image_url=image_url,
        price=price,
        price_fmt=f"₱{price:,.2f}",
        original_price_fmt=f"₱{orig_price:,.2f}",
        stock=stock,
        low_stock_threshold=low_th,
        over_stock_threshold=over_th,
        is_active=is_active,
        is_trashed=is_trashed,
        status_label="Trashed" if is_trashed else ("Active" if is_active else "Archived"),
        stock_tag=stock_tag,
        stock_color=stock_color,
        created_at=created_raw,
        updated_at=updated_fmt,
    )


def format_stock_movement(raw: dict[str, Any] | sqlite3.Row) -> StockMovementRecord:
    row = dict(raw)
    delta = int(row.get("quantity_delta", 0))
    delta_fmt = f"+{delta}" if delta > 0 else str(delta)
    created_raw = str(row.get("created_at", ""))
    created_fmt, created_ago, _ = _format_order_timestamp(created_raw)
    return StockMovementRecord(
        id=int(row.get("id", 0)),
        item_id=int(row.get("item_id") or 0),
        sku=str(row.get("sku", "")),
        item_name=str(row.get("item_name", "")),
        movement_type=str(row.get("movement_type", "ADJUST")),
        quantity_delta=delta,
        quantity_delta_fmt=delta_fmt,
        previous_stock=int(row.get("previous_stock", 0)),
        new_stock=int(row.get("new_stock", 0)),
        reason=str(row.get("reason", "Manual Adjustment")),
        reference_code=str(row.get("reference_code") or "—"),
        actor_name=str(row.get("actor_name") or "system"),
        notes=str(row.get("notes") or ""),
        created_at=created_raw,
        created_at_fmt=created_fmt,
        created_at_ago=created_ago,
    )


def format_order_record(
    raw: dict[str, Any] | sqlite3.Row, order_items: list[dict[str, Any]]
) -> OrderRecord:
    row = dict(raw)
    total_amount = float(row.get("total_amount", 0.0))
    status = str(row.get("status", "Pending"))
    status_colors = {
        "Pending": "amber",
        "Processing": "indigo",
        "Completed": "grass",
        "Cancelled": "red",
    }
    created_raw = str(row.get("created_at", ""))
    created_fmt, created_ago, is_new = _format_order_timestamp(created_raw)

    raw_notes = str(row.get("notes") or "")
    is_trashed = bool(row.get("deleted_at")) or raw_notes.startswith(_TRASH_PREFIX)
    clean_notes = raw_notes[len(_TRASH_PREFIX) :] if raw_notes.startswith(_TRASH_PREFIX) else raw_notes

    item_parts: list[str] = []
    for oi in order_items:
        qty = int(oi.get("quantity", 1))
        name = str(oi.get("item_name", "Item"))
        sub = float(oi.get("subtotal", 0.0))
        item_parts.append(f"{qty}x {name} (₱{sub:,.2f})")

    summary = " • ".join(item_parts) if item_parts else "No items"

    return OrderRecord(
        id=int(row.get("id", 0)),
        order_number=str(row.get("order_number", "")),
        user_id=str(row.get("user_id", "")),
        customer_name=str(row.get("customer_name", "")),
        customer_email=str(row.get("customer_email", "")),
        total_items=int(row.get("total_items", 0)),
        total_amount=total_amount,
        total_amount_fmt=f"₱{total_amount:,.2f}",
        status=status,
        status_color=status_colors.get(status, "gray"),
        delivery_location=str(row.get("delivery_location") or "Standard Receiving Bay"),
        payment_method=_normalize_payment_method(str(row.get("payment_method") or "Net-30 Invoice")),
        notes=clean_notes,
        created_at=created_raw,
        created_at_fmt=created_fmt,
        created_at_ago=created_ago,
        is_new_order=is_new,
        is_trashed=is_trashed,
        items_summary=summary,
    )


def _row_to_user_record(row: sqlite3.Row | dict[str, Any]) -> UserRecord:
    r = dict(row)
    return UserRecord(
        id=str(r["id"]),
        username=str(r["username"]),
        email=str(r["email"]),
        full_name=str(r["full_name"]),
        role=str(r["role"]),
        is_active=bool(r.get("is_active", True)),
        delivery_location=str(r.get("delivery_location") or ""),
        payment_method=_normalize_payment_method(str(r.get("payment_method") or "Net-30 Invoice")),
        onboarding_completed=bool(r.get("onboarding_completed", False)),
        created_at=str(r.get("created_at", "")),
    )


def authenticate_user(identifier: str, password: str) -> tuple[UserRecord | None, str]:
    if not identifier or not password:
        return None, "Please enter username/email and password."
    if len(password) > 128:
        return None, "Invalid username/email or password."

    id_kind, clean_id = sanitize_login_identifier(identifier)
    if not id_kind:
        return None, "Invalid username/email or password."

    col = "email" if id_kind == "email" else "username"
    with _DB_LOCK:
        conn = _get_conn()
        try:
            user_row = conn.execute(
                f"SELECT * FROM users WHERE LOWER({col}) = LOWER(?) LIMIT 1",
                (clean_id,),
            ).fetchone()
            if not user_row:
                return None, "Invalid username/email or password."

            stored_hash = str(user_row["password_hash"] or "")
            if not verify_password_secure(password, stored_hash):
                return None, "Invalid username/email or password."
            if not bool(user_row["is_active"]):
                return None, "Account deactivated."

            if needs_password_rehash(stored_hash):
                conn.execute(
                    "UPDATE users SET password_hash = ? WHERE id = ?",
                    (hash_password_secure(password), user_row["id"]),
                )
                conn.commit()

            return _row_to_user_record(user_row), "Success"
        finally:
            conn.close()


USERNAME_PATTERN = re.compile(r"^[a-zA-Z][a-zA-Z0-9_]{2,19}$")
FULL_NAME_PATTERN = re.compile(r"^[A-Za-z][A-Za-z\s.'-]{1,59}$")
EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def validate_registration_inputs(
    username: str,
    full_name: str,
    email: str,
    password: str,
) -> str:
    raw_user = username.strip()
    raw_name = " ".join(full_name.strip().split())
    raw_email = email.strip().lower()

    if not raw_user or not raw_name or not raw_email or not password:
        return "All fields (Username, Full Name, Email, and Password) are required."

    if not USERNAME_PATTERN.match(raw_user):
        return (
            "Invalid Username: Must be 3–20 characters, start with a letter, "
            "and contain only letters, numbers, or underscores (no spaces)."
        )

    letter_count = sum(1 for c in raw_name if c.isalpha())
    if not FULL_NAME_PATTERN.match(raw_name) or letter_count < 3:
        return (
            "Invalid Full Name: Enter at least 3 letters using letters and spaces only "
            "(no numbers or special symbols)."
        )

    if ".." in raw_email or not EMAIL_PATTERN.match(raw_email):
        return "Invalid Email: Please enter a valid email address (e.g., buyer@company.com)."

    if len(password) < 6:
        return "Invalid Password: Password must be at least 6 characters long."
    if len(password) > 128:
        return "Invalid Password: Password must be 128 characters or fewer."
    if any(c.isspace() for c in password):
        return "Invalid Password: Password cannot contain spaces."
    if not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        return "Invalid Password: Must include at least one letter and one number."

    return ""


def register_user(
    username: str,
    email: str,
    full_name: str,
    password: str,
    role: str = "user",
) -> tuple[UserRecord | None, str]:
    validation_error = validate_registration_inputs(
        username=username,
        full_name=full_name,
        email=email,
        password=password,
    )
    if validation_error:
        return None, validation_error

    clean_user = username.strip().lower()
    clean_email = email.strip().lower()
    clean_name = " ".join(full_name.strip().split())
    clean_role = role if role in ("admin", "user") else "user"
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()

    with _DB_LOCK:
        conn = _get_conn()
        try:
            u_exists = conn.execute(
                "SELECT 1 FROM users WHERE LOWER(username) = LOWER(?) LIMIT 1", (clean_user,)
            ).fetchone()
            if u_exists:
                return None, "That username is already taken. Please choose another."

            e_exists = conn.execute(
                "SELECT 1 FROM users WHERE LOWER(email) = LOWER(?) LIMIT 1", (clean_email,)
            ).fetchone()
            if e_exists:
                return None, "An account with this email already exists. Please log in instead."

            cur = conn.execute(
                """
                INSERT INTO users
                    (username, email, full_name, password_hash, role, is_active,
                     delivery_location, payment_method, onboarding_completed, created_at)
                VALUES (?, ?, ?, ?, ?, 1, '', 'Net-30 Invoice', 0, ?)
                """,
                (
                    clean_user,
                    clean_email,
                    clean_name,
                    hash_password_secure(password),
                    clean_role,
                    now_iso,
                ),
            )
            conn.commit()
            new_row = conn.execute(
                "SELECT * FROM users WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
            if not new_row:
                return None, "Registration failed."
            return _row_to_user_record(new_row), "Account created!"
        except (sqlite3.IntegrityError, *PG_INTEGRITY_ERRORS):
            conn.rollback()
            return None, "Username or email already exists."
        finally:
            conn.close()


def create_session_token(user: UserRecord) -> SessionRecord | None:
    token = f"sess_{secrets.token_urlsafe(24)}"
    now = datetime.datetime.now(datetime.timezone.utc)
    expires = now + datetime.timedelta(hours=24)
    now_iso = now.isoformat()
    exp_iso = expires.isoformat()

    with _DB_LOCK:
        conn = _get_conn()
        try:
            conn.execute(
                """
                INSERT INTO sessions (token, user_id, username, full_name, role, expires_at, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    token,
                    int(user["id"]),
                    user["username"],
                    user["full_name"],
                    user["role"],
                    exp_iso,
                    now_iso,
                ),
            )
            conn.commit()
            return SessionRecord(
                token=token,
                user_id=user["id"],
                username=user["username"],
                full_name=user["full_name"],
                role=user["role"],
                expires_at=exp_iso[:19].replace("T", " "),
                created_at=now_iso[:19].replace("T", " "),
            )
        except Exception:
            return None
        finally:
            conn.close()


def validate_session_token(token: str) -> tuple[SessionRecord | None, UserRecord | None]:
    if not token or not token.startswith("sess_"):
        return None, None

    with _DB_LOCK:
        conn = _get_conn()
        try:
            sess_row = conn.execute(
                "SELECT * FROM sessions WHERE token = ? LIMIT 1", (token,)
            ).fetchone()
            if not sess_row:
                return None, None

            expires_raw = str(sess_row["expires_at"] or "")
            try:
                exp_dt = datetime.datetime.fromisoformat(expires_raw.replace("Z", "+00:00"))
                if exp_dt.tzinfo is None:
                    exp_dt = exp_dt.replace(tzinfo=datetime.timezone.utc)
                if exp_dt < datetime.datetime.now(datetime.timezone.utc):
                    conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
                    conn.commit()
                    return None, None
            except ValueError:
                pass

            u_row = conn.execute(
                "SELECT * FROM users WHERE id = ? LIMIT 1", (sess_row["user_id"],)
            ).fetchone()
            if not u_row or not bool(u_row["is_active"]):
                return None, None

            session_rec = SessionRecord(
                token=str(sess_row["token"]),
                user_id=str(sess_row["user_id"]),
                username=str(sess_row["username"]),
                full_name=str(sess_row["full_name"]),
                role=str(u_row["role"]),
                expires_at=expires_raw[:19].replace("T", " "),
                created_at=str(sess_row["created_at"] or "")[:19].replace("T", " "),
            )
            return session_rec, _row_to_user_record(u_row)
        finally:
            conn.close()


def save_user_onboarding_in_db(
    user_id: str,
    delivery_location: str,
    payment_method: str = "Net-30 Invoice",
) -> tuple[bool, str]:
    clean_loc = " ".join(delivery_location.strip().split())
    if len(clean_loc) < 5 or sum(1 for c in clean_loc if c.isalpha()) < 3:
        return (
            False,
            "Please enter a valid company/receiving address (at least 5 characters with street/city).",
        )

    clean_payment = _normalize_payment_method(payment_method)
    with _DB_LOCK:
        conn = _get_conn()
        try:
            cur = conn.execute(
                """
                UPDATE users
                SET delivery_location = ?, payment_method = ?, onboarding_completed = 1
                WHERE id = ?
                """,
                (clean_loc, clean_payment, int(user_id)),
            )
            conn.commit()
            if cur.rowcount > 0:
                return True, f"Shipping address & {clean_payment} billing terms saved!"
            return False, "Could not save company shipping profile."
        except Exception:
            return False, "Could not save company shipping profile."
        finally:
            conn.close()


def revoke_session_token(token: str) -> bool:
    if not token:
        return False
    with _DB_LOCK:
        conn = _get_conn()
        try:
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            conn.commit()
            return True
        except Exception:
            return False
        finally:
            conn.close()


def fetch_inventory_items() -> list[InventoryItem]:
    with _DB_LOCK:
        conn = _get_conn()
        try:
            rows = conn.execute("SELECT * FROM inventory_items ORDER BY id ASC").fetchall()
            return [format_inventory_item(row) for row in rows]
        finally:
            conn.close()


def fetch_stock_movements(limit: int = 250) -> list[StockMovementRecord]:
    with _DB_LOCK:
        conn = _get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM stock_movements ORDER BY id DESC LIMIT ?",
                (max(1, min(int(limit), 1000)),),
            ).fetchall()
            return [format_stock_movement(row) for row in rows]
        finally:
            conn.close()


def record_stock_adjustment_in_db(
    item_id: int,
    delta: int,
    reason: str,
    actor_name: str = "admin",
    notes: str = "",
    reference_code: str = "",
) -> tuple[InventoryItem | None, StockMovementRecord | None, str]:
    """Atomically adjust SKU warehouse stock and append an immutable audit ledger row."""
    if delta == 0:
        return None, None, "Adjustment quantity must be non-zero."

    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
    with _DB_LOCK:
        conn = _get_conn()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            row = conn.execute(
                "SELECT * FROM inventory_items WHERE id = ?", (int(item_id),)
            ).fetchone()
            if not row:
                conn.rollback()
                return None, None, "SKU not found."

            prev_stock = int(row["stock"])
            new_stock = prev_stock + int(delta)
            if new_stock < 0:
                conn.rollback()
                return (
                    None,
                    None,
                    f"Cannot deduct {abs(delta)} units; only {prev_stock} currently in stock.",
                )

            actual_delta = new_stock - prev_stock
            m_type = "IN" if actual_delta > 0 else "OUT"
            ref = reference_code.strip() or f"ADJ-{datetime.datetime.now().strftime('%m%d')}-{secrets.token_hex(2).upper()}"

            conn.execute(
                "UPDATE inventory_items SET stock = ?, updated_at = ? WHERE id = ?",
                (new_stock, now_iso, int(item_id)),
            )
            _insert_stock_movement(
                conn,
                item_id=int(item_id),
                sku=str(row["sku"]),
                item_name=str(row["name"]),
                movement_type=m_type,
                quantity_delta=actual_delta,
                previous_stock=prev_stock,
                new_stock=new_stock,
                reason=reason.strip() or "Manual Adjustment",
                reference_code=ref,
                actor_name=actor_name or "admin",
                notes=notes,
                created_at=now_iso,
            )
            mov_id = int(conn.execute("SELECT last_insert_rowid()").fetchone()[0])
            conn.commit()

            upd_item_row = conn.execute(
                "SELECT * FROM inventory_items WHERE id = ?", (int(item_id),)
            ).fetchone()
            mov_row = conn.execute(
                "SELECT * FROM stock_movements WHERE id = ?", (mov_id,)
            ).fetchone()
            return (
                format_inventory_item(upd_item_row) if upd_item_row else None,
                format_stock_movement(mov_row) if mov_row else None,
                f"Stock updated ({prev_stock} → {new_stock}) and logged ({ref}).",
            )
        except Exception:
            conn.rollback()
            return None, None, "Failed to record stock adjustment."
        finally:
            conn.close()


def create_inventory_item(
    payload: dict[str, Any], actor_name: str = "admin"
) -> tuple[InventoryItem | None, str]:
    cat = str(payload.get("category", "Ergonomics"))
    supplier = str(payload.get("supplier_name") or "General Wholesale").strip() or "General Wholesale"
    bin_loc = str(payload.get("warehouse_bin") or "A1-01").strip().upper() or "A1-01"
    uom = str(payload.get("unit_of_measure") or "Unit").strip() or "Unit"
    img = str(payload.get("image_url") or "").strip() or DEFAULT_CATEGORY_IMAGES.get(
        cat, FALLBACK_IMAGE_URL
    )
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
    sku = str(payload.get("sku", "")).strip().upper()
    name = str(payload.get("name", "")).strip()
    stock = int(payload.get("stock", 0))

    with _DB_LOCK:
        conn = _get_conn()
        try:
            cur = conn.execute(
                """
                INSERT INTO inventory_items
                    (sku, name, category, supplier_name, warehouse_bin, unit_of_measure,
                     description, image_url, price, stock,
                     low_stock_threshold, over_stock_threshold, is_active, deleted_at, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?)
                """,
                (
                    sku,
                    name,
                    cat,
                    supplier,
                    bin_loc,
                    uom,
                    str(payload.get("description", "")).strip(),
                    img,
                    float(payload.get("price", 0.0)),
                    stock,
                    int(payload.get("low_stock_threshold", 10)),
                    int(payload.get("over_stock_threshold", 50)),
                    1 if payload.get("is_active", True) else 0,
                    now_iso,
                    now_iso,
                ),
            )
            new_id = int(cur.lastrowid or 0)
            if new_id > 0 and stock > 0:
                _insert_stock_movement(
                    conn,
                    item_id=new_id,
                    sku=sku,
                    item_name=name,
                    movement_type="IN",
                    quantity_delta=stock,
                    previous_stock=0,
                    new_stock=stock,
                    reason="New SKU Intake",
                    reference_code=f"BIN-{bin_loc}",
                    actor_name=actor_name or "admin",
                    notes=f"Supplier: {supplier}",
                    created_at=now_iso,
                )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM inventory_items WHERE id = ?", (new_id,)
            ).fetchone()
            return (format_inventory_item(row), "SKU added to warehouse.") if row else (None, "Failed to create item.")
        except (sqlite3.IntegrityError, *PG_INTEGRITY_ERRORS):
            conn.rollback()
            return None, "SKU already exists."
        except Exception:
            conn.rollback()
            return None, "Failed to create item."
        finally:
            conn.close()


def update_inventory_item(
    item_id: int,
    payload: dict[str, Any],
    actor_name: str = "admin",
    stock_reason: str = "Catalog Stock Edit",
) -> tuple[InventoryItem | None, str]:
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
    allowed_fields = {
        "sku",
        "name",
        "category",
        "supplier_name",
        "warehouse_bin",
        "unit_of_measure",
        "description",
        "image_url",
        "price",
        "stock",
        "low_stock_threshold",
        "over_stock_threshold",
        "is_active",
        "deleted_at",
    }
    updates: dict[str, Any] = {k: v for k, v in payload.items() if k in allowed_fields}
    if "is_active" in updates:
        updates["is_active"] = 1 if updates["is_active"] else 0
    if "warehouse_bin" in updates:
        updates["warehouse_bin"] = str(updates["warehouse_bin"] or "A1-01").strip().upper() or "A1-01"
    updates["updated_at"] = now_iso

    set_clause = ", ".join(f"{k} = ?" for k in updates.keys())
    values = [*updates.values(), item_id]

    with _DB_LOCK:
        conn = _get_conn()
        try:
            prev_row = conn.execute(
                "SELECT sku, name, stock, warehouse_bin FROM inventory_items WHERE id = ?",
                (item_id,),
            ).fetchone()
            conn.execute(
                f"UPDATE inventory_items SET {set_clause} WHERE id = ?",
                values,
            )
            if prev_row and "stock" in updates:
                prev_stock = int(prev_row["stock"])
                new_stock = int(updates["stock"])
                delta = new_stock - prev_stock
                if delta != 0:
                    _insert_stock_movement(
                        conn,
                        item_id=item_id,
                        sku=str(updates.get("sku", prev_row["sku"])),
                        item_name=str(updates.get("name", prev_row["name"])),
                        movement_type="IN" if delta > 0 else "OUT",
                        quantity_delta=delta,
                        previous_stock=prev_stock,
                        new_stock=new_stock,
                        reason=stock_reason,
                        reference_code=f"BIN-{updates.get('warehouse_bin', prev_row['warehouse_bin'])}",
                        actor_name=actor_name or "admin",
                        notes="Updated via inventory console",
                        created_at=now_iso,
                    )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM inventory_items WHERE id = ?", (item_id,)
            ).fetchone()
            if row:
                return format_inventory_item(row), "SKU updated."
            return None, "SKU updated."
        except (sqlite3.IntegrityError, *PG_INTEGRITY_ERRORS):
            conn.rollback()
            return None, "SKU conflict."
        except Exception:
            conn.rollback()
            return None, "Failed to update item."
        finally:
            conn.close()


def trash_inventory_item(item_id: int, current_desc: str = "") -> tuple[InventoryItem | None, str]:
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
    clean_desc = (
        current_desc[len(_TRASH_PREFIX) :]
        if current_desc.startswith(_TRASH_PREFIX)
        else current_desc
    )
    with _DB_LOCK:
        conn = _get_conn()
        try:
            conn.execute(
                """
                UPDATE inventory_items
                SET is_active = 0, deleted_at = ?, description = ?, updated_at = ?
                WHERE id = ?
                """,
                (now_iso, clean_desc, now_iso, item_id),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM inventory_items WHERE id = ?", (item_id,)
            ).fetchone()
            return (format_inventory_item(row) if row else None), "Moved to Trash."
        except Exception:
            return None, "Failed to move item to Trash."
        finally:
            conn.close()


def restore_trashed_inventory_item(
    item_id: int, current_desc: str = ""
) -> tuple[InventoryItem | None, str]:
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
    clean_desc = (
        current_desc[len(_TRASH_PREFIX) :]
        if current_desc.startswith(_TRASH_PREFIX)
        else current_desc
    )
    with _DB_LOCK:
        conn = _get_conn()
        try:
            conn.execute(
                """
                UPDATE inventory_items
                SET is_active = 1, deleted_at = NULL, description = ?, updated_at = ?
                WHERE id = ?
                """,
                (clean_desc, now_iso, item_id),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM inventory_items WHERE id = ?", (item_id,)
            ).fetchone()
            return (format_inventory_item(row) if row else None), "Restored from Trash."
        except Exception:
            return None, "Failed to restore item."
        finally:
            conn.close()


def trash_order_in_db(order_id: int, current_notes: str = "") -> tuple[bool, str]:
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
    clean_notes = (
        current_notes[len(_TRASH_PREFIX) :]
        if current_notes.startswith(_TRASH_PREFIX)
        else current_notes
    )
    with _DB_LOCK:
        conn = _get_conn()
        try:
            cur = conn.execute(
                "UPDATE orders SET deleted_at = ?, notes = ? WHERE id = ?",
                (now_iso, clean_notes, order_id),
            )
            conn.commit()
            if cur.rowcount > 0:
                return True, f"Purchase Order #{order_id} moved to Trash."
            return False, "Failed to move order to Trash."
        except Exception:
            return False, "Failed to move order to Trash."
        finally:
            conn.close()


def restore_trashed_order_in_db(order_id: int, current_notes: str = "") -> tuple[bool, str]:
    clean_notes = (
        current_notes[len(_TRASH_PREFIX) :]
        if current_notes.startswith(_TRASH_PREFIX)
        else current_notes
    )
    with _DB_LOCK:
        conn = _get_conn()
        try:
            cur = conn.execute(
                "UPDATE orders SET deleted_at = NULL, notes = ? WHERE id = ?",
                (clean_notes, order_id),
            )
            conn.commit()
            if cur.rowcount > 0:
                return True, f"Purchase Order #{order_id} restored from Trash."
            return False, "Failed to restore order."
        except Exception:
            return False, "Failed to restore order."
        finally:
            conn.close()


def delete_inventory_item(item_id: int) -> tuple[bool, str]:
    with _DB_LOCK:
        conn = _get_conn()
        try:
            conn.execute("UPDATE order_items SET item_id = NULL WHERE item_id = ?", (item_id,))
            conn.execute("UPDATE stock_movements SET item_id = NULL WHERE item_id = ?", (item_id,))
            conn.execute("DELETE FROM user_cart_items WHERE item_id = ?", (item_id,))
            cur = conn.execute("DELETE FROM inventory_items WHERE id = ?", (item_id,))
            conn.commit()
            if cur.rowcount > 0:
                return True, "SKU deleted."
            return False, "Failed to delete item."
        except Exception:
            return False, "Failed to delete item."
        finally:
            conn.close()


def fetch_orders(user_id: str | None = None) -> list[OrderRecord]:
    with _DB_LOCK:
        conn = _get_conn()
        try:
            if user_id:
                orders_raw = conn.execute(
                    "SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC",
                    (int(user_id),),
                ).fetchall()
            else:
                orders_raw = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()

            if not orders_raw:
                return []

            order_ids = [int(o["id"]) for o in orders_raw]
            placeholders = ",".join("?" for _ in order_ids)
            oi_rows = conn.execute(
                f"SELECT * FROM order_items WHERE order_id IN ({placeholders}) ORDER BY id ASC",
                order_ids,
            ).fetchall()

            items_by_order: dict[int, list[dict[str, Any]]] = {}
            for oi in oi_rows:
                oid = int(oi["order_id"])
                items_by_order.setdefault(oid, []).append(dict(oi))

            records = [
                format_order_record(o_row, items_by_order.get(int(o_row["id"]), []))
                for o_row in orders_raw
            ]
            if user_id:
                return [o for o in records if not o["is_trashed"]]
            return records
        finally:
            conn.close()


def process_checkout_order(
    user: UserRecord,
    cart_items: list[CartItem],
    notes: str,
    delivery_location: str = "",
    payment_method: str = "Net-30 Invoice",
) -> tuple[OrderRecord | None, str]:
    if not cart_items:
        return None, "Purchase Order draft is empty."

    clean_location = delivery_location.strip() or user.get("delivery_location", "").strip()
    if not clean_location:
        return None, "Please enter a shipping destination before submitting a Purchase Order."

    clean_payment = _normalize_payment_method(payment_method or user.get("payment_method", "Net-30 Invoice"))
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()

    with _DB_LOCK:
        conn = _get_conn()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            live_items_map: dict[int, dict[str, Any]] = {}

            for c_item in cart_items:
                iid = int(c_item["item_id"])
                db_item = conn.execute(
                    "SELECT * FROM inventory_items WHERE id = ?", (iid,)
                ).fetchone()
                if not db_item:
                    conn.rollback()
                    return None, f"'{c_item['name']}' is unavailable."
                if not bool(db_item["is_active"]) or db_item["deleted_at"] is not None:
                    conn.rollback()
                    return None, f"'{c_item['name']}' has been archived and is unavailable."
                available_stock = int(db_item["stock"])
                if c_item["quantity"] > available_stock:
                    conn.rollback()
                    return None, f"Only {available_stock} left for '{c_item['name']}'."
                live_items_map[iid] = dict(db_item)

            order_number = f"PO-{datetime.datetime.now().strftime('%m%d')}-{secrets.token_hex(2).upper()}"
            line_payloads: list[dict[str, Any]] = []
            total_qty = 0
            total_amount = 0.0

            for c_item in cart_items:
                iid = int(c_item["item_id"])
                live = live_items_map[iid]
                qty = int(c_item["quantity"])
                unit_p = float(live["price"])
                sub = round(qty * unit_p, 2)
                prev_stock = int(live["stock"])
                new_stock = max(0, prev_stock - qty)

                conn.execute(
                    "UPDATE inventory_items SET stock = ?, updated_at = ? WHERE id = ?",
                    (new_stock, now_iso, iid),
                )
                _insert_stock_movement(
                    conn,
                    item_id=iid,
                    sku=str(live["sku"]),
                    item_name=str(live["name"]),
                    movement_type="OUT",
                    quantity_delta=-qty,
                    previous_stock=prev_stock,
                    new_stock=new_stock,
                    reason="Purchase Order",
                    reference_code=order_number,
                    actor_name=user["username"],
                    notes=f"{clean_payment} • Ship to: {clean_location}",
                    created_at=now_iso,
                )
                total_qty += qty
                total_amount += sub
                line_payloads.append(
                    {
                        "item_id": iid,
                        "item_name": str(live["name"]),
                        "sku": str(live["sku"]),
                        "unit_price": unit_p,
                        "quantity": qty,
                        "subtotal": sub,
                    }
                )

            total_amount = round(total_amount, 2)
            clean_notes = notes.strip() or f"{clean_payment} • Ship to: {clean_location}"

            cur = conn.execute(
                """
                INSERT INTO orders
                    (order_number, user_id, customer_name, customer_email, total_items,
                     total_amount, status, delivery_location, payment_method, notes, deleted_at, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 'Pending', ?, ?, ?, NULL, ?)
                """,
                (
                    order_number,
                    int(user["id"]),
                    user["full_name"],
                    user["email"],
                    total_qty,
                    total_amount,
                    clean_location,
                    clean_payment,
                    clean_notes,
                    now_iso,
                ),
            )
            order_id = int(cur.lastrowid or 0)

            for lp in line_payloads:
                conn.execute(
                    """
                    INSERT INTO order_items
                        (order_id, item_id, item_name, sku, unit_price, quantity, subtotal)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        order_id,
                        lp["item_id"],
                        lp["item_name"],
                        lp["sku"],
                        lp["unit_price"],
                        lp["quantity"],
                        lp["subtotal"],
                    ),
                )

            conn.commit()
            created_order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
            return (
                format_order_record(created_order, line_payloads),
                f"Purchase Order {order_number} issued!",
            )
        except Exception:
            conn.rollback()
            return None, "Could not submit Purchase Order."
        finally:
            conn.close()


def update_order_status_in_db(
    order_id: int, new_status: str, actor_name: str = "admin"
) -> tuple[bool, str]:
    if new_status not in ("Pending", "Processing", "Completed", "Cancelled"):
        return False, "Invalid status."

    with _DB_LOCK:
        conn = _get_conn()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            ord_row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
            if not ord_row:
                conn.rollback()
                return False, "Purchase Order not found."

            order_number = str(ord_row["order_number"] or f"PO-{order_id}")
            old_status = str(ord_row["status"] or "Pending")
            if old_status == new_status:
                conn.rollback()
                return False, f"{order_number} is already {new_status}."

            allowed_transitions: dict[str, set[str]] = {
                "Pending": {"Processing", "Cancelled"},
                "Processing": {"Completed", "Cancelled"},
                "Completed": set(),
                "Cancelled": {"Pending"},
            }
            if new_status not in allowed_transitions.get(old_status, set()):
                conn.rollback()
                if old_status == "Completed":
                    return False, f"{order_number} is already Completed and finalized."
                if old_status == "Pending" and new_status == "Completed":
                    return False, "Move order to 'Processing' before marking it 'Completed'."
                return False, f"Cannot move order from {old_status} to {new_status}."

            now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
            oi_rows = conn.execute(
                "SELECT * FROM order_items WHERE order_id = ?", (order_id,)
            ).fetchall()

            reactivate_lines: list[tuple[int, str, str, int, int]] = []
            if old_status == "Cancelled" and new_status == "Pending":
                for line in oi_rows:
                    iid = line["item_id"]
                    qty = int(line["quantity"] or 0)
                    item_name = str(line["item_name"] or "Item")
                    sku_val = str(line["sku"] or "")
                    if qty <= 0:
                        continue
                    if iid is None:
                        conn.rollback()
                        return False, f"Cannot reopen: '{item_name}' no longer exists."
                    ir = conn.execute(
                        "SELECT stock, is_active, deleted_at, sku, name FROM inventory_items WHERE id = ?",
                        (iid,),
                    ).fetchone()
                    if not ir:
                        conn.rollback()
                        return False, f"Cannot reopen: '{item_name}' no longer exists."
                    if not bool(ir["is_active"]) or ir["deleted_at"] is not None:
                        conn.rollback()
                        return False, f"Cannot reopen: '{item_name}' is currently archived."
                    cur_stock = int(ir["stock"])
                    if cur_stock < qty:
                        conn.rollback()
                        return (
                            False,
                            f"Cannot reopen: only {cur_stock} in stock for '{item_name}' (needs {qty}).",
                        )
                    reactivate_lines.append((int(iid), str(ir["sku"] or sku_val), str(ir["name"] or item_name), cur_stock, qty))

            conn.execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, order_id))

            if new_status == "Cancelled" and old_status != "Cancelled":
                for line in oi_rows:
                    iid = line["item_id"]
                    qty = int(line["quantity"] or 0)
                    if iid is not None and qty > 0:
                        ir = conn.execute(
                            "SELECT stock, sku, name FROM inventory_items WHERE id = ?", (int(iid),)
                        ).fetchone()
                        if ir:
                            prev_st = int(ir["stock"])
                            next_st = prev_st + qty
                            conn.execute(
                                "UPDATE inventory_items SET stock = ?, updated_at = ? WHERE id = ?",
                                (next_st, now_iso, int(iid)),
                            )
                            _insert_stock_movement(
                                conn,
                                item_id=int(iid),
                                sku=str(ir["sku"]),
                                item_name=str(ir["name"]),
                                movement_type="IN",
                                quantity_delta=qty,
                                previous_stock=prev_st,
                                new_stock=next_st,
                                reason="Order Cancelled",
                                reference_code=order_number,
                                actor_name=actor_name or "system",
                                notes="Reserved stock restored to warehouse",
                                created_at=now_iso,
                            )
                conn.commit()
                return True, f"{order_number} cancelled & stock restored."

            if old_status == "Cancelled" and new_status == "Pending":
                for iid, sku_val, item_name, cur_stock, qty in reactivate_lines:
                    next_st = max(0, cur_stock - qty)
                    conn.execute(
                        "UPDATE inventory_items SET stock = ?, updated_at = ? WHERE id = ?",
                        (next_st, now_iso, iid),
                    )
                    _insert_stock_movement(
                        conn,
                        item_id=iid,
                        sku=sku_val,
                        item_name=item_name,
                        movement_type="OUT",
                        quantity_delta=-qty,
                        previous_stock=cur_stock,
                        new_stock=next_st,
                        reason="Order Reopened",
                        reference_code=order_number,
                        actor_name=actor_name or "admin",
                        notes="Stock re-allocated for reopened PO",
                        created_at=now_iso,
                    )
                conn.commit()
                return True, f"{order_number} reopened (Pending) & stock reserved."

            conn.commit()
            return True, f"{order_number} marked {new_status}."
        except Exception:
            conn.rollback()
            return False, "Failed to update status."
        finally:
            conn.close()


def delete_order_in_db(order_id: int, actor_name: str = "admin") -> tuple[bool, str]:
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
    with _DB_LOCK:
        conn = _get_conn()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            ord_row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
            if not ord_row:
                conn.rollback()
                return False, "Purchase Order not found."

            order_number = str(ord_row["order_number"] or f"PO-{order_id}")
            old_status = str(ord_row["status"] or "Pending")
            if old_status in ("Pending", "Processing"):
                oi_rows = conn.execute(
                    "SELECT item_id, quantity FROM order_items WHERE order_id = ?", (order_id,)
                ).fetchall()
                for line in oi_rows:
                    iid = line["item_id"]
                    qty = int(line["quantity"] or 0)
                    if iid is not None and qty > 0:
                        ir = conn.execute(
                            "SELECT stock, sku, name FROM inventory_items WHERE id = ?", (int(iid),)
                        ).fetchone()
                        if ir:
                            prev_st = int(ir["stock"])
                            next_st = prev_st + qty
                            conn.execute(
                                "UPDATE inventory_items SET stock = ?, updated_at = ? WHERE id = ?",
                                (next_st, now_iso, int(iid)),
                            )
                            _insert_stock_movement(
                                conn,
                                item_id=int(iid),
                                sku=str(ir["sku"]),
                                item_name=str(ir["name"]),
                                movement_type="IN",
                                quantity_delta=qty,
                                previous_stock=prev_st,
                                new_stock=next_st,
                                reason="Order Deleted",
                                reference_code=order_number,
                                actor_name=actor_name or "admin",
                                notes="Reserved stock returned upon PO deletion",
                                created_at=now_iso,
                            )

            conn.execute("DELETE FROM order_items WHERE order_id = ?", (order_id,))
            cur = conn.execute("DELETE FROM orders WHERE id = ?", (order_id,))
            conn.commit()
            if cur.rowcount > 0:
                return True, f"{order_number} deleted."
            return False, "Failed to delete order."
        except Exception:
            conn.rollback()
            return False, "Failed to delete order."
        finally:
            conn.close()


def get_admin_pin_from_db() -> tuple[str, bool]:
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
    with _DB_LOCK:
        conn = _get_conn()
        try:
            row = conn.execute(
                "SELECT setting_value FROM app_settings WHERE setting_key = 'admin_signup_pin'"
            ).fetchone()
            if row and str(row["setting_value"]).strip():
                return str(row["setting_value"]).strip(), True
            conn.execute(
                """
                INSERT OR REPLACE INTO app_settings (setting_key, setting_value, updated_at)
                VALUES ('admin_signup_pin', ?, ?)
                """,
                (_DEFAULT_ADMIN_PIN, now_iso),
            )
            conn.commit()
            return _DEFAULT_ADMIN_PIN, True
        finally:
            conn.close()


def verify_admin_pin_in_db(pin_input: str) -> tuple[bool, str]:
    entered = pin_input.strip()
    if not entered:
        return False, "Please enter the Admin PIN."
    stored_pin, _ = get_admin_pin_from_db()
    if secrets.compare_digest(entered, stored_pin):
        return True, "PIN verified. Admin registration unlocked."
    return False, "Incorrect PIN."


def update_admin_pin_in_db(current_pin: str, new_pin: str) -> tuple[bool, str]:
    clean_cur = current_pin.strip()
    clean_new = new_pin.strip()

    if len(clean_new) < 4 or len(clean_new) > 16 or " " in clean_new:
        return False, "New PIN must be 4–16 characters with no spaces."

    stored_pin, _ = get_admin_pin_from_db()
    if not secrets.compare_digest(clean_cur, stored_pin):
        return False, "Current Admin PIN is incorrect."

    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
    with _DB_LOCK:
        conn = _get_conn()
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO app_settings (setting_key, setting_value, updated_at)
                VALUES ('admin_signup_pin', ?, ?)
                """,
                (clean_new, now_iso),
            )
            conn.commit()
            return True, "Admin Sign-Up PIN updated in database."
        except Exception:
            return False, "Could not update Admin PIN. Please try again."
        finally:
            conn.close()


def hydrate_cart_pairs(
    pairs: list[tuple[int, int]], live_items: list[InventoryItem] | None = None
) -> list[CartItem]:
    if not pairs:
        return []
    catalog = live_items if live_items else fetch_inventory_items()
    by_id = {i["id"]: i for i in catalog}
    result: list[CartItem] = []
    for iid, qty in pairs:
        live = by_id.get(iid)
        if not live or not live["is_active"] or live["is_trashed"] or live["stock"] <= 0 or qty <= 0:
            continue
        clamped_qty = min(qty, live["stock"])
        sub = round(clamped_qty * live["price"], 2)
        result.append(
            CartItem(
                item_id=live["id"],
                sku=live["sku"],
                name=live["name"],
                category=live["category"],
                warehouse_bin=live["warehouse_bin"],
                image_url=live["image_url"],
                unit_price=live["price"],
                unit_price_fmt=live["price_fmt"],
                quantity=clamped_qty,
                max_stock=live["stock"],
                subtotal=sub,
                subtotal_fmt=f"₱{sub:,.2f}",
            )
        )
    return result


def save_user_cart_in_db(
    user_id: str, cart_items: list[CartItem], username: str = "buyer"
) -> bool:
    if not user_id:
        return False
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
    clean_pairs: list[tuple[int, int]] = [
        (int(c["item_id"]), int(c["quantity"]))
        for c in cart_items
        if int(c["quantity"]) > 0
    ]

    with _DB_LOCK:
        conn = _get_conn()
        try:
            uid_int = int(user_id)
            conn.execute("DELETE FROM user_cart_items WHERE user_id = ?", (uid_int,))
            for iid, qty in clean_pairs:
                conn.execute(
                    """
                    INSERT INTO user_cart_items (user_id, item_id, quantity, updated_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (uid_int, iid, qty, now_iso),
                )
            conn.commit()
            return True
        except Exception:
            return False
        finally:
            conn.close()


def fetch_user_cart_pairs_from_db(user_id: str) -> tuple[list[tuple[int, int]], bool]:
    if not user_id:
        return [], False
    with _DB_LOCK:
        conn = _get_conn()
        try:
            rows = conn.execute(
                "SELECT item_id, quantity FROM user_cart_items WHERE user_id = ? ORDER BY id ASC",
                (int(user_id),),
            ).fetchall()
            pairs = [
                (int(r["item_id"]), int(r["quantity"]))
                for r in rows
                if int(r["item_id"]) > 0 and int(r["quantity"]) > 0
            ]
            return pairs, True
        except Exception:
            return [], False
        finally:
            conn.close()


def fetch_user_cart_from_db(
    user_id: str, live_items: list[InventoryItem] | None = None
) -> tuple[list[CartItem], bool]:
    pairs, ok = fetch_user_cart_pairs_from_db(user_id)
    if not ok:
        return [], False
    return hydrate_cart_pairs(pairs, live_items), True


def fetch_all_active_carts_from_db(
    live_items: list[InventoryItem],
) -> tuple[list[ActiveCartSummary], bool]:
    catalog = live_items if live_items else fetch_inventory_items()
    grouped: dict[str, list[tuple[int, int, str]]] = {}
    users_by_id: dict[str, dict[str, Any]] = {}

    with _DB_LOCK:
        conn = _get_conn()
        try:
            rows = conn.execute(
                """
                SELECT c.user_id, c.item_id, c.quantity, c.updated_at,
                       u.username, u.full_name, u.email, u.delivery_location
                FROM user_cart_items c
                JOIN users u ON u.id = c.user_id
                ORDER BY c.updated_at DESC
                """
            ).fetchall()
            for row in rows:
                uid = str(row["user_id"])
                iid = int(row["item_id"])
                qty = int(row["quantity"])
                ts = str(row["updated_at"] or "")
                users_by_id[uid] = dict(row)
                if iid > 0 and qty > 0:
                    grouped.setdefault(uid, []).append((iid, qty, ts))
        except Exception:
            return [], False
        finally:
            conn.close()

    if not grouped:
        return [], True

    items_by_id = {i["id"]: i for i in catalog}
    summaries: list[ActiveCartSummary] = []
    for uid, rows in grouped.items():
        u = users_by_id.get(uid, {})
        parts: list[str] = []
        total_qty = 0
        total_amt = 0.0
        latest_ts = ""
        for iid, qty, ts in rows:
            live = items_by_id.get(iid)
            if not live or not live["is_active"] or live["is_trashed"] or live["stock"] <= 0 or qty <= 0:
                continue
            clamped = min(qty, live["stock"])
            sub = round(clamped * live["price"], 2)
            total_qty += clamped
            total_amt += sub
            parts.append(f"{clamped}x {live['name']} (₱{sub:,.2f})")
            if ts > latest_ts:
                latest_ts = ts
        if total_qty <= 0:
            continue
        ts_fmt, ts_ago, _ = _format_order_timestamp(latest_ts)
        updated_display = f"{ts_fmt} • {ts_ago}" if ts_ago else (ts_fmt or "Just now")
        summaries.append(
            ActiveCartSummary(
                user_id=uid,
                username=str(u.get("username") or "buyer"),
                full_name=str(u.get("full_name") or "Buyer"),
                email=str(u.get("email") or ""),
                delivery_location=str(u.get("delivery_location") or "Not set yet"),
                total_items=total_qty,
                total_amount=round(total_amt, 2),
                total_amount_fmt=f"₱{total_amt:,.2f}",
                items_summary=" • ".join(parts),
                updated_at_fmt=updated_display,
            )
        )
    return summaries, True


def fetch_order_items_for_reorder(order_id: int) -> list[tuple[int, int]]:
    with _DB_LOCK:
        conn = _get_conn()
        try:
            rows = conn.execute(
                "SELECT item_id, quantity FROM order_items WHERE order_id = ?",
                (order_id,),
            ).fetchall()
            out: list[tuple[int, int]] = []
            for r in rows:
                iid = r["item_id"]
                qty = int(r["quantity"] or 0)
                if iid is not None and qty > 0:
                    out.append((int(iid), qty))
            return out
        except Exception:
            return []
        finally:
            conn.close()
