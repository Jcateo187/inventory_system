"""Reflex Substate for Real-Time Analytics Charts & Non-Blocking Async FX Valuation.

Demonstrates Reflex performance & state optimization best practices:
- Modular substate inheritance (`class AnalyticsState(InventoryState)`)
- Backend-only vars (`_...`) excluded from WebSocket state serialization
- Cached computed vars (`@rx.var(cache=True)`) for reactive `rx.recharts` datasets
- Non-blocking `@rx.event(background=True)` `httpx.AsyncClient` handler with
  strict `async with self:` state locking and loading/error guards
"""

from __future__ import annotations

import datetime
import logging
import time
from typing import Any

import httpx
import reflex as rx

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


class AnalyticsState(InventoryState):
    """Admin Analytics & Live Multi-Currency Valuation Substate inheriting live data from InventoryState."""

    # Backend-only vars (underscore prefix => NEVER serialized over WebSocket)
    _last_fx_fetch_ts: float = 0.0
    _fx_rates_raw: dict[str, float] = {}

    # Lean frontend UI state vars for async FX sync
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
        """Reactive BarChart dataset: On-hand stock vs. Reorder point per active SKU."""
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

    def open_analytics_tab(self):
        """Switch to Analytics tab and auto-sync live FX once in the background."""
        self.set_admin_active_tab("analytics")
        if self._last_fx_fetch_ts == 0.0 and not self.is_fetching_fx:
            return AnalyticsState.fetch_live_fx_rates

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
