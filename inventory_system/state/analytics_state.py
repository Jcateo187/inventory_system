"""Reflex Substate for Real-Time Analytics Charts, Background Telemetry Streaming & Async FX Sync.

Demonstrates Reflex performance & state optimization best practices:
- Modular substate inheritance (`class AnalyticsState(InventoryState)`)
- Backend-only vars (`_...`) excluded from WebSocket state serialization
- Cached computed vars (`@rx.var(cache=True)`) for reactive `rx.recharts` datasets
- Non-blocking `@rx.event(background=True)` streaming & `httpx.AsyncClient` handlers
  with strict `async with self:` state locking and loading/error guards
"""

from __future__ import annotations

import asyncio
import datetime
import logging
import time
from typing import Any

import httpx
import reflex as rx

from inventory_system.services.sqlite_client import (
    fetch_all_active_carts_from_db,
    fetch_inventory_items,
    fetch_orders,
    fetch_stock_movements,
)
from inventory_system.state.inventory_state import InventoryState

logger = logging.getLogger("reflexstock.analytics")

CATEGORY_CHART_COLORS: dict[str, str] = {
    "Ergonomics": "#EA4C89",
    "Lighting": "#6366F1",
    "Stationery": "#10B981",
    "Organization": "#F59E0B",
    "Breakroom": "#0D0C22",
}

FALLBACK_PALETTE: list[str] = [
    "#EA4C89",
    "#6366F1",
    "#10B981",
    "#F59E0B",
    "#0D0C22",
    "#06B6D4",
]

FX_API_URL = "https://open.er-api.com/v6/latest/PHP"
MAX_TELEMETRY_POINTS = 16
MAX_STREAM_TICKS = 120


def _collect_live_warehouse_snapshot() -> dict[str, Any]:
    """Read live database warehouse metrics off the main event loop and measure DB query latency."""
    t0 = time.perf_counter()
    items = fetch_inventory_items()
    orders = fetch_orders()
    movements = fetch_stock_movements(limit=250)
    carts, _ = fetch_all_active_carts_from_db(items)
    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    active_items = [i for i in items if i["is_active"] and not i["is_trashed"]]
    active_orders = [o for o in orders if not o["is_trashed"]]

    total_stock = sum(i["stock"] for i in active_items)
    inv_value = round(sum(i["price"] * i["stock"] for i in active_items), 2)
    low_stock = sum(1 for i in active_items if i["stock_tag"] in ("Low Stock", "Out of Stock"))
    pending_pos = sum(1 for o in active_orders if o["status"] in ("Pending", "Processing"))
    now_label = datetime.datetime.now().strftime("%H:%M:%S")

    return {
        "items": items,
        "orders": orders,
        "movements": movements,
        "carts": carts,
        "point": {
            "time": now_label,
            "stock_units": total_stock,
            "inv_value_k": round(inv_value / 1000.0, 2),
            "low_stock": low_stock,
            "pending_pos": pending_pos,
            "active_drafts": len(carts),
            "latency_ms": latency_ms,
        },
        "latency_ms": latency_ms,
        "now_label": now_label,
    }


class AnalyticsState(InventoryState):
    """Admin Analytics & Live Streaming Substate inheriting live data from InventoryState."""

    # Backend-only vars (underscore prefix => NEVER serialized over WebSocket)
    _stream_running: bool = False
    _stream_tick_count: int = 0
    _last_fx_fetch_ts: float = 0.0
    _fx_rates_raw: dict[str, float] = {}

    # Lean frontend UI state vars for live streaming & async FX sync
    is_streaming: bool = False
    stream_error: str = ""
    stream_last_tick_fmt: str = "Standby"
    stream_latency_ms: float = 0.0
    stream_ticks_completed: int = 0
    telemetry_points: list[dict[str, Any]] = []

    is_fetching_fx: bool = False
    fx_error: str = ""
    fx_source_label: str = "Reference PHP Base"
    fx_updated_at: str = "Not synced yet"
    fx_usd_rate: float = 0.0172
    fx_eur_rate: float = 0.0158
    fx_jpy_rate: float = 2.62

    @rx.var(cache=True)
    def total_inventory_value_num(self) -> float:
        return round(sum(i["price"] * i["stock"] for i in self.active_items), 2)

    @rx.var(cache=True)
    def live_valuation_usd_fmt(self) -> str:
        val = self.total_inventory_value_num * self.fx_usd_rate
        return f"${val:,.2f}"

    @rx.var(cache=True)
    def live_valuation_eur_fmt(self) -> str:
        val = self.total_inventory_value_num * self.fx_eur_rate
        return f"€{val:,.2f}"

    @rx.var(cache=True)
    def live_valuation_jpy_fmt(self) -> str:
        val = self.total_inventory_value_num * self.fx_jpy_rate
        return f"¥{val:,.0f}"

    @rx.var(cache=True)
    def stock_vs_reorder_chart_data(self) -> list[dict[str, Any]]:
        """Reactive BarChart dataset: On-hand stock vs. Reorder point per SKU."""
        ranked = sorted(
            self.active_items,
            key=lambda x: (x["stock"] - x["low_stock_threshold"], x["sku"]),
        )[:10]
        return [
            {
                "sku": item["sku"],
                "name": item["name"][:18] + ("…" if len(item["name"]) > 18 else ""),
                "stock": item["stock"],
                "reorder": item["low_stock_threshold"],
                "overstock": item["over_stock_threshold"],
            }
            for item in ranked
        ]

    @rx.var(cache=True)
    def category_valuation_chart_data(self) -> list[dict[str, Any]]:
        """Reactive PieChart/Donut dataset: Inventory value (PHP) & units grouped by category."""
        totals: dict[str, dict[str, float | int]] = {}
        for item in self.active_items:
            cat = item["category"] or "Other"
            entry = totals.setdefault(cat, {"value": 0.0, "units": 0})
            entry["value"] = float(entry["value"]) + (item["price"] * item["stock"])
            entry["units"] = int(entry["units"]) + item["stock"]

        chart_rows: list[dict[str, Any]] = []
        for idx, (cat, agg) in enumerate(
            sorted(totals.items(), key=lambda kv: kv[1]["value"], reverse=True)
        ):
            color = CATEGORY_CHART_COLORS.get(cat, FALLBACK_PALETTE[idx % len(FALLBACK_PALETTE)])
            chart_rows.append(
                {
                    "name": cat,
                    "value": round(float(agg["value"]), 2),
                    "value_fmt": f"₱{float(agg['value']):,.0f}",
                    "units": int(agg["units"]),
                    "fill": color,
                }
            )
        return chart_rows

    @rx.var(cache=True)
    def po_revenue_trend_chart_data(self) -> list[dict[str, Any]]:
        """Reactive AreaChart dataset: Chronological Purchase Order invoice revenue & units."""
        chronological = sorted(
            [o for o in self.active_orders if o["status"] != "Cancelled"],
            key=lambda x: x["id"],
        )[-12:]
        return [
            {
                "po": o["order_number"].replace("PO-", "#"),
                "revenue": round(o["total_amount"], 2),
                "units": o["total_items"],
                "status": o["status"],
            }
            for o in chronological
        ]

    @rx.var(cache=True)
    def movement_flow_chart_data(self) -> list[dict[str, Any]]:
        """Reactive BarChart dataset: Inbound (IN) vs Outbound (OUT) flow for active non-trashed SKUs."""
        active_skus = {i["sku"] for i in self.active_items}
        agg: dict[str, dict[str, int]] = {}
        for mv in self.stock_movements:
            sku = mv["sku"] or ""
            if not sku or (active_skus and sku not in active_skus):
                continue
            bucket = agg.setdefault(sku, {"inbound": 0, "outbound": 0})
            delta = abs(int(mv["quantity_delta"]))
            if mv["movement_type"] == "IN":
                bucket["inbound"] += delta
            elif mv["movement_type"] == "OUT":
                bucket["outbound"] += delta

        ranked = sorted(
            agg.items(),
            key=lambda kv: kv[1]["inbound"] + kv[1]["outbound"],
            reverse=True,
        )[:8]
        return [
            {
                "sku": sku,
                "inbound": counts["inbound"],
                "outbound": counts["outbound"],
            }
            for sku, counts in ranked
        ]

    @rx.var(cache=True)
    def has_telemetry_points(self) -> bool:
        return len(self.telemetry_points) > 0

    def seed_initial_telemetry(self) -> None:
        """Populate or refresh an immediate baseline snapshot once live inventory is loaded."""
        if (
            self.telemetry_points
            and not (
                len(self.telemetry_points) == 1
                and self.telemetry_points[0].get("stock_units", 0) == 0
                and self.total_units_in_stock > 0
            )
        ):
            return
        now_label = datetime.datetime.now().strftime("%H:%M:%S")
        self.telemetry_points = [
            {
                "time": now_label,
                "stock_units": self.total_units_in_stock,
                "inv_value_k": round(self.total_inventory_value_num / 1000.0, 2),
                "low_stock": self.low_stock_count,
                "pending_pos": self.pending_orders_count + self.processing_orders_count,
                "active_drafts": self.active_carts_count,
                "latency_ms": self.stream_latency_ms or 1.0,
            }
        ]
        self.stream_last_tick_fmt = now_label

    def open_analytics_tab(self):
        """Switch to Analytics tab, refresh baseline telemetry, and auto-sync live FX once."""
        self.set_admin_active_tab("analytics")
        self.seed_initial_telemetry()
        if self._last_fx_fetch_ts == 0.0 and not self.is_fetching_fx:
            return AnalyticsState.fetch_live_fx_rates

    def stop_live_telemetry_stream(self) -> None:
        """Signal any active background telemetry loop to stop gracefully."""
        self._stream_running = False
        self.is_streaming = False

    @rx.event(background=True)
    async def toggle_live_telemetry_stream(self):
        """Non-blocking background task streaming live Supabase telemetry every 2.5s with state locking."""
        async with self:
            if self._stream_running:
                self._stream_running = False
                self.is_streaming = False
                return
            self._stream_running = True
            self._stream_tick_count = 0
            self.is_streaming = True
            self.stream_error = ""
            # Seed immediate baseline point so chart renders instantly before first remote round-trip
            if not self.telemetry_points:
                now_lbl = datetime.datetime.now().strftime("%H:%M:%S")
                self.telemetry_points = [
                    {
                        "time": now_lbl,
                        "stock_units": self.total_units_in_stock,
                        "inv_value_k": round(self.total_inventory_value_num / 1000.0, 2),
                        "low_stock": self.low_stock_count,
                        "pending_pos": self.pending_orders_count + self.processing_orders_count,
                        "active_drafts": self.active_carts_count,
                        "latency_ms": self.stream_latency_ms or 1.0,
                    }
                ]
                self.stream_last_tick_fmt = now_lbl

        try:
            for _ in range(MAX_STREAM_TICKS):
                async with self:
                    if not self._stream_running:
                        break

                snapshot = await asyncio.to_thread(_collect_live_warehouse_snapshot)

                async with self:
                    if not self._stream_running:
                        break
                    self.items = snapshot["items"]
                    self.all_orders = snapshot["orders"]
                    self.stock_movements = snapshot["movements"]
                    self.active_carts = snapshot["carts"]
                    self.has_loaded_data = True
                    self.stream_latency_ms = snapshot["latency_ms"]
                    self.stream_last_tick_fmt = snapshot["now_label"]
                    self._stream_tick_count += 1
                    self.stream_ticks_completed = self._stream_tick_count

                    updated_points = list(self.telemetry_points)
                    updated_points.append(snapshot["point"])
                    if len(updated_points) > MAX_TELEMETRY_POINTS:
                        updated_points = updated_points[-MAX_TELEMETRY_POINTS:]
                    self.telemetry_points = updated_points

                await asyncio.sleep(2.5)
        except Exception as exc:
            logger.warning("Background telemetry stream encountered an error: %s", exc)
            async with self:
                self.stream_error = f"Live telemetry stream paused: {exc}"
        finally:
            async with self:
                self._stream_running = False
                self.is_streaming = False

    @rx.event(background=True)
    async def fetch_live_fx_rates(self):
        """Non-blocking httpx async API fetch for PHP -> USD/EUR/JPY rates with state locking & error guards."""
        async with self:
            if self.is_fetching_fx:
                return
            self.is_fetching_fx = True
            self.fx_error = ""
            fallback_eur = self.fx_eur_rate
            fallback_jpy = self.fx_jpy_rate

        try:
            async with httpx.AsyncClient(timeout=6.0) as client:
                resp = await client.get(FX_API_URL)
                resp.raise_for_status()
                payload = resp.json()

            rates = payload.get("rates") if isinstance(payload, dict) else None
            if not isinstance(rates, dict) or "USD" not in rates:
                raise ValueError("Unexpected exchange rate API payload.")

            usd = float(rates["USD"])
            eur = float(rates.get("EUR", fallback_eur))
            jpy = float(rates.get("JPY", fallback_jpy))
            synced_at = datetime.datetime.now().strftime("%H:%M:%S")

            async with self:
                self._fx_rates_raw = {"USD": usd, "EUR": eur, "JPY": jpy}
                self._last_fx_fetch_ts = time.time()
                self.fx_usd_rate = round(usd, 6)
                self.fx_eur_rate = round(eur, 6)
                self.fx_jpy_rate = round(jpy, 4)
                self.fx_source_label = "Live FX API (httpx)"
                self.fx_updated_at = f"Synced {synced_at}"
                self.fx_error = ""
        except Exception as exc:
            logger.info("FX API fetch fallback activated: %s", exc)
            async with self:
                self.fx_error = (
                    "Live FX endpoint unreachable right now — displaying cached PHP reference rates."
                )
        finally:
            async with self:
                self.is_fetching_fx = False
