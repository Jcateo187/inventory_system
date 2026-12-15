"""ReflexStock Dribbble-Style Reactive Analytics & Live Telemetry Streaming Dashboard (rx.recharts)."""

from typing import Any

import reflex as rx

from inventory_system.state.analytics_state import AnalyticsState
from inventory_system.state.inventory_state import InventoryState


def _chart_card(
    eyebrow: str,
    title: str,
    subtitle: str,
    content: rx.Component,
    right_slot: rx.Component | None = None,
) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.hstack(
                rx.vstack(
                    rx.text(
                        eyebrow,
                        font_size="10px",
                        weight="bold",
                        color="#EA4C89",
                        style={"fontFamily": "'IBM Plex Mono', monospace", "letterSpacing": "0.08em"},
                    ),
                    rx.heading(
                        title,
                        size="4",
                        weight="bold",
                        color="#0D0C22",
                        style={"fontFamily": "'Source Serif 4', Georgia, serif"},
                    ),
                    rx.text(subtitle, size="1", color="#6E6D7A"),
                    spacing="0",
                    align="start",
                ),
                rx.spacer(),
                right_slot if right_slot is not None else rx.fragment(),
                width="100%",
                align="start",
                wrap="wrap",
                spacing="2",
            ),
            content,
            spacing="4",
            width="100%",
        ),
        padding=rx.breakpoints(initial="16px", sm="20px 22px"),
        border_radius="18px",
        background="#FFFFFF",
        border="1px solid #E7E7E9",
        box_shadow="0 4px 24px rgba(13, 12, 34, 0.04)",
        width="100%",
        min_width="0",
        overflow="hidden",
    )


def _category_legend_chip(entry: dict[str, Any]) -> rx.Component:
    return rx.hstack(
        rx.box(
            width="9px",
            height="9px",
            border_radius="999px",
            background=entry["fill"],
            flex_shrink="0",
        ),
        rx.text(entry["name"], size="1", weight="bold", color="#0D0C22"),
        rx.text(
            entry["value_fmt"],
            font_size="10px",
            weight="bold",
            color="#3D3D4E",
            style={"fontFamily": "'IBM Plex Mono', monospace"},
        ),
        rx.text(
            f"({entry['units']}u)",
            font_size="10px",
            color="#6E6D7A",
            style={"fontFamily": "'IBM Plex Mono', monospace"},
        ),
        spacing="1",
        align="center",
        padding_x="10px",
        padding_y="4px",
        border_radius="999px",
        background="#F8F7F4",
        border="1px solid #E7E7E9",
    )


def _fx_currency_tile(label: str, value: rx.Var[str], sub: str, accent: str) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.text(
                label,
                font_size="10px",
                weight="bold",
                color="#6E6D7A",
                style={"fontFamily": "'IBM Plex Mono', monospace", "letterSpacing": "0.06em"},
            ),
            rx.text(
                value,
                size="5",
                weight="bold",
                color=accent,
                style={"fontFamily": "'IBM Plex Mono', monospace"},
            ),
            rx.text(sub, size="1", color="#6E6D7A"),
            spacing="1",
            align="start",
        ),
        padding="14px 16px",
        border_radius="14px",
        background="#F8F7F4",
        border="1px solid #E7E7E9",
        width="100%",
    )


def _live_telemetry_stream_card() -> rx.Component:
    controls = rx.hstack(
        rx.box(
            rx.hstack(
                rx.box(
                    width="7px",
                    height="7px",
                    border_radius="999px",
                    background=rx.cond(AnalyticsState.is_streaming, "#10B981", "#9E9EA7"),
                ),
                rx.text(
                    rx.cond(
                        AnalyticsState.is_streaming,
                        rx.cond(
                            AnalyticsState.stream_latency_ms > 0,
                            f"LIVE • {AnalyticsState.stream_latency_ms}ms",
                            "LIVE • SYNCING",
                        ),
                        "STANDBY",
                    ),
                    font_size="10px",
                    weight="bold",
                    color=rx.cond(AnalyticsState.is_streaming, "#059669", "#6E6D7A"),
                    style={"fontFamily": "'IBM Plex Mono', monospace"},
                ),
                spacing="1",
                align="center",
            ),
            padding_x="10px",
            padding_y="5px",
            border_radius="999px",
            background=rx.cond(AnalyticsState.is_streaming, "#ECFDF5", "#F8F7F4"),
            border="1px solid #E7E7E9",
        ),
        rx.button(
            rx.icon(rx.cond(AnalyticsState.is_streaming, "square", "radio"), size=13),
            rx.cond(AnalyticsState.is_streaming, "Stop Stream", "Start Live Stream"),
            size="1",
            radius="full",
            on_click=AnalyticsState.toggle_live_telemetry_stream,
            style=rx.cond(
                AnalyticsState.is_streaming,
                {
                    "background": "#0D0C22",
                    "color": "#FFFFFF",
                    "fontWeight": "bold",
                    "cursor": "pointer",
                },
                {
                    "background": "#EA4C89",
                    "color": "#FFFFFF",
                    "fontWeight": "bold",
                    "cursor": "pointer",
                },
            ),
        ),
        spacing="2",
        align="center",
        wrap="wrap",
    )

    body = rx.vstack(
        rx.cond(
            AnalyticsState.stream_error != "",
            rx.callout(
                AnalyticsState.stream_error,
                icon="triangle-alert",
                color_scheme="crimson",
                size="1",
                width="100%",
            ),
            rx.fragment(),
        ),
        rx.cond(
            AnalyticsState.has_telemetry_points,
            rx.box(
                rx.recharts.line_chart(
                    rx.recharts.cartesian_grid(stroke_dasharray="3 3", stroke="#E7E7E9"),
                    rx.recharts.x_axis(data_key="time", tick={"fontSize": 10, "fill": "#6E6D7A"}),
                    rx.recharts.y_axis(
                        y_axis_id="left",
                        tick={"fontSize": 11, "fill": "#EA4C89"},
                        width=44,
                    ),
                    rx.recharts.y_axis(
                        y_axis_id="right",
                        orientation="right",
                        tick={"fontSize": 11, "fill": "#6366F1"},
                        width=48,
                    ),
                    rx.recharts.graphing_tooltip(),
                    rx.recharts.legend(),
                    rx.recharts.line(
                        data_key="stock_units",
                        y_axis_id="left",
                        name="Active Stock Units",
                        stroke="#EA4C89",
                        stroke_width=2.5,
                        type_="monotone",
                        dot=True,
                        is_animation_active=False,
                    ),
                    rx.recharts.line(
                        data_key="latency_ms",
                        y_axis_id="right",
                        name="DB Latency (ms)",
                        stroke="#6366F1",
                        stroke_width=2,
                        type_="monotone",
                        dot=True,
                        is_animation_active=False,
                    ),
                    data=AnalyticsState.telemetry_points,
                    width="100%",
                    height=230,
                    margin={"top": 8, "right": 8, "left": 0, "bottom": 4},
                ),
                width="100%",
                min_width="0",
            ),
            rx.center(
                rx.text(
                    rx.cond(
                        AnalyticsState.is_streaming,
                        "Collecting live telemetry from Supabase...",
                        "Click Start Live Stream to begin non-blocking 2.5s telemetry ticks.",
                    ),
                    size="2",
                    color="#6E6D7A",
                ),
                height="230px",
                width="100%",
                background="#F8F7F4",
                border_radius="14px",
            ),
        ),
        rx.hstack(
            rx.text(
                f"Last tick: {AnalyticsState.stream_last_tick_fmt}",
                font_size="11px",
                color="#6E6D7A",
                style={"fontFamily": "'IBM Plex Mono', monospace"},
            ),
            rx.spacer(),
            rx.text(
                f"Ticks: {AnalyticsState.stream_ticks_completed} • @rx.event(background=True)",
                font_size="11px",
                color="#6E6D7A",
                style={"fontFamily": "'IBM Plex Mono', monospace"},
            ),
            width="100%",
            wrap="wrap",
            spacing="2",
        ),
        spacing="3",
        width="100%",
    )

    return _chart_card(
        "NON-BLOCKING BACKGROUND STREAM",
        "Live Warehouse Telemetry Feed",
        "Streams live Supabase stock totals & query latency asynchronously using background state locking.",
        body,
        controls,
    )


def _async_fx_valuation_card() -> rx.Component:
    controls = rx.button(
        rx.icon("refresh-cw", size=13),
        "Sync Live FX",
        size="1",
        radius="full",
        loading=AnalyticsState.is_fetching_fx,
        on_click=AnalyticsState.fetch_live_fx_rates,
        style={
            "background": "#0D0C22",
            "color": "#FFFFFF",
            "fontWeight": "bold",
            "cursor": "pointer",
        },
    )

    body = rx.vstack(
        rx.cond(
            AnalyticsState.fx_error != "",
            rx.callout(
                AnalyticsState.fx_error,
                icon="info",
                color_scheme="amber",
                size="1",
                width="100%",
            ),
            rx.fragment(),
        ),
        rx.grid(
            _fx_currency_tile(
                "PHP BASE VALUATION",
                InventoryState.total_inventory_value_fmt,
                f"{InventoryState.total_units_in_stock} active units",
                "#0D0C22",
            ),
            _fx_currency_tile(
                "USD EQUIVALENT",
                AnalyticsState.live_valuation_usd_fmt,
                f"Rate: {AnalyticsState.fx_usd_rate}",
                "#EA4C89",
            ),
            _fx_currency_tile(
                "EUR EQUIVALENT",
                AnalyticsState.live_valuation_eur_fmt,
                f"Rate: {AnalyticsState.fx_eur_rate}",
                "#6366F1",
            ),
            _fx_currency_tile(
                "JPY EQUIVALENT",
                AnalyticsState.live_valuation_jpy_fmt,
                f"Rate: {AnalyticsState.fx_jpy_rate}",
                "#059669",
            ),
            columns=rx.breakpoints(initial="1", sm="2"),
            spacing="3",
            width="100%",
        ),
        rx.hstack(
            rx.badge(AnalyticsState.fx_source_label, color_scheme="iris", variant="soft", radius="full", size="1"),
            rx.badge(AnalyticsState.fx_updated_at, color_scheme="gray", variant="soft", radius="full", size="1"),
            rx.spacer(),
            rx.text(
                "httpx.AsyncClient • @rx.var(cache=True)",
                font_size="10px",
                color="#6E6D7A",
                style={"fontFamily": "'IBM Plex Mono', monospace"},
            ),
            width="100%",
            align="center",
            wrap="wrap",
            spacing="2",
        ),
        spacing="3",
        width="100%",
    )

    return _chart_card(
        "ASYNC EXTERNAL API (HTTPX)",
        "Multi-Currency Warehouse Valuation",
        "Non-blocking live FX conversion of Supabase warehouse inventory value with graceful offline fallback.",
        body,
        controls,
    )


def _stock_vs_reorder_chart_card() -> rx.Component:
    body = rx.cond(
        AnalyticsState.stock_vs_reorder_chart_data.length() > 0,
        rx.box(
            rx.recharts.bar_chart(
                rx.recharts.cartesian_grid(stroke_dasharray="3 3", stroke="#E7E7E9"),
                rx.recharts.x_axis(
                    data_key="sku",
                    interval=0,
                    angle=-25,
                    text_anchor="end",
                    height=54,
                    tick={"fontSize": 10, "fill": "#6E6D7A"},
                ),
                rx.recharts.y_axis(tick={"fontSize": 11, "fill": "#6E6D7A"}, width=38),
                rx.recharts.graphing_tooltip(),
                rx.recharts.legend(),
                rx.recharts.bar(
                    data_key="stock",
                    name="On-Hand Stock",
                    fill="#EA4C89",
                    radius=[6, 6, 0, 0],
                    is_animation_active=False,
                ),
                rx.recharts.bar(
                    data_key="reorder",
                    name="Reorder Threshold",
                    fill="#0D0C22",
                    radius=[6, 6, 0, 0],
                    is_animation_active=False,
                ),
                data=AnalyticsState.stock_vs_reorder_chart_data,
                width="100%",
                height=285,
                margin={"top": 8, "right": 16, "left": 0, "bottom": 8},
            ),
            width="100%",
            min_width="0",
        ),
        rx.center(
            rx.text("Add active SKUs to visualize live stock vs. reorder thresholds.", size="2", color="#6E6D7A"),
            height="285px",
            width="100%",
            background="#F8F7F4",
            border_radius="14px",
        ),
    )
    return _chart_card(
        "REACTIVE INVENTORY HEALTH",
        "Stock Level vs. Reorder Threshold",
        "Active SKUs ranked by stock margin — auto-updates immediately on PO checkout or restock.",
        body,
        rx.badge(
            f"{InventoryState.low_stock_count} Low / Out",
            color_scheme="crimson",
            variant="soft",
            radius="full",
            size="1",
        ),
    )


def _category_valuation_donut_card() -> rx.Component:
    body = rx.cond(
        AnalyticsState.category_valuation_chart_data.length() > 0,
        rx.vstack(
            rx.box(
                rx.recharts.pie_chart(
                    rx.recharts.pie(
                        data=AnalyticsState.category_valuation_chart_data,
                        data_key="value",
                        name_key="name",
                        cx="50%",
                        cy="50%",
                        inner_radius="54%",
                        outer_radius="84%",
                        padding_angle=3,
                        stroke="#FFFFFF",
                        label=False,
                        is_animation_active=False,
                    ),
                    rx.recharts.graphing_tooltip(),
                    width="100%",
                    height=225,
                ),
                width="100%",
                min_width="0",
            ),
            rx.hstack(
                rx.foreach(AnalyticsState.category_valuation_chart_data, _category_legend_chip),
                spacing="2",
                wrap="wrap",
                justify="center",
                width="100%",
            ),
            spacing="3",
            width="100%",
        ),
        rx.center(
            rx.text("No active inventory valuation data available yet.", size="2", color="#6E6D7A"),
            height="265px",
            width="100%",
            background="#F8F7F4",
            border_radius="14px",
        ),
    )
    return _chart_card(
        "PORTFOLIO ALLOCATION",
        "Inventory Valuation by Category",
        "Live wholesale asset distribution (PHP) across active warehouse categories.",
        body,
        rx.badge(
            f"{InventoryState.active_sku_count} Active SKUs",
            color_scheme="jade",
            variant="soft",
            radius="full",
            size="1",
        ),
    )


def _po_revenue_area_chart_card() -> rx.Component:
    body = rx.cond(
        AnalyticsState.po_revenue_trend_chart_data.length() > 0,
        rx.box(
            rx.recharts.area_chart(
                rx.recharts.cartesian_grid(stroke_dasharray="3 3", stroke="#E7E7E9"),
                rx.recharts.x_axis(
                    data_key="po",
                    interval=0,
                    angle=-15,
                    text_anchor="end",
                    height=44,
                    tick={"fontSize": 10, "fill": "#6E6D7A"},
                ),
                rx.recharts.y_axis(tick={"fontSize": 11, "fill": "#6E6D7A"}, width=56),
                rx.recharts.graphing_tooltip(),
                rx.recharts.legend(),
                rx.recharts.area(
                    data_key="revenue",
                    name="PO Invoice Total (₱)",
                    stroke="#EA4C89",
                    fill="#FCE7F3",
                    stroke_width=2.5,
                    type_="monotone",
                    is_animation_active=False,
                ),
                data=AnalyticsState.po_revenue_trend_chart_data,
                width="100%",
                height=275,
                margin={"top": 8, "right": 16, "left": 4, "bottom": 6},
            ),
            width="100%",
            min_width="0",
        ),
        rx.center(
            rx.text("Issue a Purchase Order to populate live revenue trends.", size="2", color="#6E6D7A"),
            height="275px",
            width="100%",
            background="#F8F7F4",
            border_radius="14px",
        ),
    )
    return _chart_card(
        "PROCUREMENT VELOCITY",
        "Purchase Order Revenue Trend",
        "Chronological non-cancelled PO invoice totals synced live from Supabase.",
        body,
        rx.badge(
            InventoryState.total_revenue_fmt,
            color_scheme="crimson",
            variant="soft",
            radius="full",
            size="1",
        ),
    )


def _movement_flow_bar_chart_card() -> rx.Component:
    body = rx.cond(
        AnalyticsState.movement_flow_chart_data.length() > 0,
        rx.box(
            rx.recharts.bar_chart(
                rx.recharts.cartesian_grid(stroke_dasharray="3 3", stroke="#E7E7E9"),
                rx.recharts.x_axis(
                    data_key="sku",
                    interval=0,
                    angle=-25,
                    text_anchor="end",
                    height=54,
                    tick={"fontSize": 10, "fill": "#6E6D7A"},
                ),
                rx.recharts.y_axis(tick={"fontSize": 11, "fill": "#6E6D7A"}, width=38),
                rx.recharts.graphing_tooltip(),
                rx.recharts.legend(),
                rx.recharts.bar(
                    data_key="inbound",
                    name="Inbound (IN)",
                    fill="#10B981",
                    radius=[6, 6, 0, 0],
                    is_animation_active=False,
                ),
                rx.recharts.bar(
                    data_key="outbound",
                    name="Outbound (OUT)",
                    fill="#EA4C89",
                    radius=[6, 6, 0, 0],
                    is_animation_active=False,
                ),
                data=AnalyticsState.movement_flow_chart_data,
                width="100%",
                height=275,
                margin={"top": 8, "right": 16, "left": 0, "bottom": 8},
            ),
            width="100%",
            min_width="0",
        ),
        rx.center(
            rx.text("Log stock adjustments or issue POs to view active SKU inbound/outbound flow.", size="2", color="#6E6D7A"),
            height="275px",
            width="100%",
            background="#F8F7F4",
            border_radius="14px",
        ),
    )
    return _chart_card(
        "STOCK LEDGER ANALYTICS",
        "Inbound vs. Outbound Unit Flow",
        "Aggregated restocks, returns, and PO dispatches for active SKUs from the live Supabase ledger.",
        body,
        rx.badge(
            f"{InventoryState.total_movements_count} Entries",
            color_scheme="jade",
            variant="soft",
            radius="full",
            size="1",
        ),
    )


def analytics_dashboard_section() -> rx.Component:
    """Complete Dribbble-styled Analytics & Real-Time Streaming view for the Admin Console."""
    return rx.vstack(
        rx.grid(
            _live_telemetry_stream_card(),
            _async_fx_valuation_card(),
            columns=rx.breakpoints(initial="1", lg="2"),
            spacing="4",
            width="100%",
        ),
        rx.grid(
            _stock_vs_reorder_chart_card(),
            _category_valuation_donut_card(),
            columns=rx.breakpoints(initial="1", lg="2"),
            spacing="4",
            width="100%",
        ),
        rx.grid(
            _po_revenue_area_chart_card(),
            _movement_flow_bar_chart_card(),
            columns=rx.breakpoints(initial="1", lg="2"),
            spacing="4",
            width="100%",
        ),
        spacing="4",
        width="100%",
    )
