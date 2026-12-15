"""ReflexStock Dribbble-Style B2B Warehouse Operations Console (Inventory, Stock Ledger, Purchase Orders & Draft POs)."""

import reflex as rx

from inventory_system.components.analytics_charts import analytics_dashboard_section
from inventory_system.components.badges import (
    category_badge,
    item_active_badge,
    order_status_badge,
    stock_status_badge,
)
from inventory_system.components.guards import admin_route_guard
from inventory_system.components.inventory_modals import (
    admin_order_detail_modal,
    admin_pin_settings_modal,
    delete_confirmation_modal,
    delete_order_confirmation_modal,
    empty_trash_confirmation_modal,
    inventory_item_modal,
    stock_adjustment_modal,
)
from inventory_system.components.navbar import (
    mobile_nav_drawer,
    mobile_top_navbar,
    pagination_bar,
    reflexstock_top_header,
)
from inventory_system.components.skeletons import (
    active_carts_table_skeleton,
    admin_orders_table_skeleton,
    inventory_table_skeleton,
    kpi_grid_skeleton,
)
from inventory_system.models import (
    ActiveCartSummary,
    InventoryItem,
    OrderRecord,
    StockMovementRecord,
)
from inventory_system.state.analytics_state import AnalyticsState
from inventory_system.state.inventory_state import CATEGORIES, InventoryState

STOCK_FILTERS: list[str] = [
    "All",
    "Optimal Stock",
    "Low Stock",
    "Over-Stock",
    "Out of Stock",
]

ORDER_STATUS_FILTERS: list[str] = [
    "All",
    "Pending",
    "Processing",
    "Completed",
    "Cancelled",
]

MOVEMENT_TYPE_FILTERS: list[str] = [
    "All",
    "IN",
    "OUT",
]

INV_SORT_OPTIONS: list[str] = [
    "Newest",
    "Oldest",
    "Stock: Low to High",
    "Price: High to Low",
]

ORDER_SORT_OPTIONS: list[str] = [
    "Newest",
    "Oldest",
    "Highest Total",
    "Lowest Total",
]


def _select_mode_toggle_button() -> rx.Component:
    return rx.icon_button(
        rx.icon("list-checks", size=15),
        size="2",
        radius="full",
        variant=rx.cond(InventoryState.select_mode, "solid", "outline"),
        color_scheme=rx.cond(InventoryState.select_mode, "crimson", "gray"),
        title="Batch Select Rows",
        on_click=InventoryState.toggle_select_mode,
        cursor="pointer",
    )


def _select_all_header_cell() -> rx.Component:
    return rx.cond(
        InventoryState.select_mode,
        rx.table.column_header_cell(
            rx.icon_button(
                rx.cond(
                    InventoryState.is_all_current_page_selected,
                    rx.icon("square-check", size=15),
                    rx.icon("square", size=15),
                ),
                size="1",
                radius="full",
                variant="ghost",
                color_scheme=rx.cond(
                    InventoryState.is_all_current_page_selected, "crimson", "gray"
                ),
                title="Select all on page",
                on_click=InventoryState.toggle_select_all_current_page,
                cursor="pointer",
            ),
            width="42px",
        ),
        rx.fragment(),
    )


def _item_select_cell(item_id: rx.Var[int]) -> rx.Component:
    is_checked = InventoryState.selected_item_ids.contains(item_id)
    return rx.cond(
        InventoryState.select_mode,
        rx.table.cell(
            rx.icon_button(
                rx.cond(
                    is_checked,
                    rx.icon("square-check", size=15),
                    rx.icon("square", size=15),
                ),
                size="1",
                radius="full",
                variant="ghost",
                color_scheme=rx.cond(is_checked, "crimson", "gray"),
                title="Select",
                on_click=InventoryState.toggle_select_item(item_id),
                cursor="pointer",
            ),
            width="42px",
        ),
        rx.fragment(),
    )


def _order_select_cell(order_id: rx.Var[int]) -> rx.Component:
    is_checked = InventoryState.selected_order_ids.contains(order_id)
    return rx.cond(
        InventoryState.select_mode,
        rx.table.cell(
            rx.icon_button(
                rx.cond(
                    is_checked,
                    rx.icon("square-check", size=15),
                    rx.icon("square", size=15),
                ),
                size="1",
                radius="full",
                variant="ghost",
                color_scheme=rx.cond(is_checked, "crimson", "gray"),
                title="Select",
                on_click=InventoryState.toggle_select_order(order_id),
                cursor="pointer",
            ),
            width="42px",
        ),
        rx.fragment(),
    )


def _clearable_search_input(
    placeholder: str,
    value: rx.Var[str],
    on_change,
    on_clear,
    icon_color: str = "#EA4C89",
    max_w: str = "340px",
) -> rx.Component:
    """Debounced 250ms pill search bar keeping WebSocket payloads lean during fast typing."""
    return rx.hstack(
        rx.icon("search", size=15, color=icon_color, flex_shrink="0"),
        rx.debounce_input(
            rx.el.input(
                placeholder=placeholder,
                value=value,
                on_change=on_change,
                style={
                    "width": "100%",
                    "border": "none",
                    "outline": "none",
                    "background": "transparent",
                    "fontSize": "13px",
                    "color": "#0D0C22",
                },
            ),
            debounce_timeout=250,
            force_notify_by_enter=True,
            force_notify_on_blur=True,
        ),
        rx.cond(
            value != "",
            rx.icon_button(
                rx.icon("x", size=13),
                size="1",
                radius="full",
                variant="ghost",
                color_scheme="gray",
                title="Clear search",
                on_click=on_clear,
                cursor="pointer",
            ),
            rx.fragment(),
        ),
        align="center",
        spacing="2",
        width="100%",
        max_width=rx.breakpoints(initial="100%", md=max_w),
        height="38px",
        padding_x="14px",
        border_radius="999px",
        background="#F3F3F6",
        border="1px solid #E7E7E9",
    )


def _bulk_action_bar(mode: str) -> rx.Component:
    if mode == "inventory":
        action_controls = rx.hstack(
            rx.button(
                rx.icon("archive", size=13),
                "Archive",
                size="1",
                radius="full",
                variant="soft",
                color_scheme="amber",
                loading=InventoryState.is_bulk_acting,
                on_click=InventoryState.bulk_archive_selected_items,
                cursor="pointer",
            ),
            rx.icon_button(
                rx.icon("trash-2", size=14),
                size="1",
                radius="full",
                variant="soft",
                color_scheme="crimson",
                title="Move Selected to Trash",
                loading=InventoryState.is_bulk_acting,
                on_click=InventoryState.bulk_trash_selected_items,
                cursor="pointer",
            ),
            spacing="2",
            align="center",
        )
    elif mode == "archive":
        action_controls = rx.hstack(
            rx.button(
                rx.icon("archive-restore", size=13),
                "Restore",
                size="1",
                radius="full",
                variant="soft",
                color_scheme="jade",
                loading=InventoryState.is_bulk_acting,
                on_click=InventoryState.bulk_restore_selected_archived_items,
                cursor="pointer",
            ),
            rx.icon_button(
                rx.icon("trash-2", size=14),
                size="1",
                radius="full",
                variant="soft",
                color_scheme="crimson",
                title="Move Selected to Trash",
                loading=InventoryState.is_bulk_acting,
                on_click=InventoryState.bulk_trash_selected_items,
                cursor="pointer",
            ),
            spacing="2",
            align="center",
        )
    elif mode == "orders":
        action_controls = rx.icon_button(
            rx.icon("trash-2", size=14),
            size="1",
            radius="full",
            variant="soft",
            color_scheme="crimson",
            title="Move Selected to Trash",
            loading=InventoryState.is_bulk_acting,
            on_click=InventoryState.bulk_trash_selected_orders,
            cursor="pointer",
        )
    elif mode == "trash_products":
        action_controls = rx.hstack(
            rx.button(
                rx.icon("rotate-ccw", size=13),
                "Restore",
                size="1",
                radius="full",
                variant="soft",
                color_scheme="jade",
                loading=InventoryState.is_bulk_acting,
                on_click=InventoryState.bulk_restore_selected_trashed_items,
                cursor="pointer",
            ),
            rx.icon_button(
                rx.icon("trash-2", size=14),
                size="1",
                radius="full",
                variant="solid",
                color_scheme="crimson",
                title="Delete Selected Permanently",
                loading=InventoryState.is_bulk_acting,
                on_click=InventoryState.bulk_delete_selected_trashed_items,
                cursor="pointer",
            ),
            spacing="2",
            align="center",
        )
    else:
        action_controls = rx.hstack(
            rx.button(
                rx.icon("rotate-ccw", size=13),
                "Restore",
                size="1",
                radius="full",
                variant="soft",
                color_scheme="jade",
                loading=InventoryState.is_bulk_acting,
                on_click=InventoryState.bulk_restore_selected_trashed_orders,
                cursor="pointer",
            ),
            rx.icon_button(
                rx.icon("trash-2", size=14),
                size="1",
                radius="full",
                variant="solid",
                color_scheme="crimson",
                title="Delete Selected Permanently",
                loading=InventoryState.is_bulk_acting,
                on_click=InventoryState.bulk_delete_selected_trashed_orders,
                cursor="pointer",
            ),
            spacing="2",
            align="center",
        )

    return rx.cond(
        InventoryState.selected_count > 0,
        rx.box(
            rx.hstack(
                rx.badge(
                    f"{InventoryState.selected_count} SELECTED",
                    color_scheme="crimson",
                    variant="solid",
                    radius="full",
                    size="1",
                ),
                action_controls,
                rx.spacer(),
                rx.icon_button(
                    rx.icon("x", size=14),
                    size="1",
                    radius="full",
                    variant="ghost",
                    color_scheme="gray",
                    title="Clear selection",
                    on_click=InventoryState.clear_selections,
                    cursor="pointer",
                ),
                align="center",
                spacing="3",
                width="100%",
                wrap="wrap",
            ),
            padding="10px 20px",
            background="#FDF2F8",
            border_bottom="1px solid #FBCFE8",
            width="100%",
        ),
        rx.fragment(),
    )


def _dribbble_kpi_card(
    code_label: str,
    value: rx.Var | str,
    sub: rx.Var | str,
    icon_name: str,
    icon_color: str,
    icon_bg: str,
    on_click_handler=None,
) -> rx.Component:
    return rx.box(
        rx.hstack(
            rx.vstack(
                rx.text(
                    code_label,
                    font_size="10px",
                    weight="bold",
                    color="#6E6D7A",
                    style={"fontFamily": "'IBM Plex Mono', monospace", "letterSpacing": "0.06em"},
                ),
                rx.heading(
                    value,
                    size="6",
                    weight="bold",
                    color="#0D0C22",
                    style={"fontFamily": "'IBM Plex Mono', monospace"},
                ),
                rx.text(sub, size="1", color="#6E6D7A"),
                spacing="1",
                align="start",
            ),
            rx.spacer(),
            rx.center(
                rx.icon(icon_name, size=19, color=icon_color),
                width="44px",
                height="44px",
                border_radius="999px",
                background=icon_bg,
                flex_shrink="0",
            ),
            width="100%",
            align="center",
            spacing="3",
        ),
        padding="18px 20px",
        border_radius="16px",
        background="#FFFFFF",
        border="1px solid #E7E7E9",
        box_shadow="0 4px 20px rgba(13, 12, 34, 0.04)",
        cursor="pointer" if on_click_handler is not None else "default",
        _hover={
            "border_color": "#EA4C89",
            "transform": "translateY(-2px)",
            "box_shadow": "0 10px 28px rgba(13, 12, 34, 0.08)",
        }
        if on_click_handler is not None
        else {},
        transition="all 0.18s ease",
        on_click=on_click_handler,
    )


def _stock_filter_tab(label: str) -> rx.Component:
    is_selected = InventoryState.selected_stock_filter == label
    return rx.button(
        label,
        size="1",
        radius="full",
        on_click=InventoryState.set_selected_stock_filter(label),
        style=rx.cond(
            is_selected,
            {
                "background": "#0D0C22",
                "color": "#FFFFFF",
                "fontWeight": "bold",
                "cursor": "pointer",
            },
            {
                "background": "#FFFFFF",
                "color": "#3D3D4E",
                "border": "1px solid #E7E7E9",
                "cursor": "pointer",
            },
        ),
    )


def _render_inventory_row(item: InventoryItem) -> rx.Component:
    is_busy = InventoryState.mutating_item_id == item["id"]
    is_stock_busy = is_busy & (InventoryState.mutating_item_action == "stock")
    is_edit_busy = is_busy & (InventoryState.mutating_item_action == "edit")
    is_archive_busy = is_busy & (InventoryState.mutating_item_action == "archive")
    is_trash_busy = is_busy & (
        (InventoryState.mutating_item_action == "trash")
        | (InventoryState.mutating_item_action == "delete")
    )
    is_tag_busy = (is_stock_busy & InventoryState.mutating_stock_tag_will_change) | is_edit_busy

    stock_changed = InventoryState.stock_changed_ids.contains(item["id"])
    tag_changed = InventoryState.stock_tag_changed_ids.contains(item["id"])
    price_changed = InventoryState.price_changed_ids.contains(item["id"])
    info_changed = InventoryState.info_changed_ids.contains(item["id"])

    return rx.table.row(
        _item_select_cell(item["id"]),
        rx.table.cell(
            rx.hstack(
                rx.image(
                    src=item["image_url"],
                    width="46px",
                    height="38px",
                    border_radius="10px",
                    object_fit="cover",
                ),
                rx.vstack(
                    rx.text(
                        item["name"],
                        weight="bold",
                        size="2",
                        color=rx.cond(info_changed, "#EA4C89", "#0D0C22"),
                    ),
                    rx.hstack(
                        rx.text(
                            item["sku"],
                            size="1",
                            weight="bold",
                            color="#EA4C89",
                            style={"fontFamily": "'IBM Plex Mono', monospace"},
                        ),
                        rx.text("•", size="1", color="#9E9EA7"),
                        category_badge(item["category"]),
                        spacing="1",
                        align="center",
                        wrap="wrap",
                    ),
                    spacing="1",
                    align="start",
                ),
                spacing="3",
                align="center",
            )
        ),
        rx.table.cell(
            rx.vstack(
                rx.box(
                    rx.text(
                        f"BIN {item['warehouse_bin']}",
                        font_size="10px",
                        weight="bold",
                        color="#0D0C22",
                        style={"fontFamily": "'IBM Plex Mono', monospace"},
                    ),
                    padding_x="8px",
                    padding_y="2px",
                    border_radius="999px",
                    background="#F8F7F4",
                    border="1px solid #E7E7E9",
                    display="inline-block",
                ),
                rx.text(item["supplier_name"], size="1", color="#6E6D7A"),
                spacing="1",
                align="start",
            )
        ),
        rx.table.cell(
            rx.skeleton(
                rx.vstack(
                    rx.box(
                        rx.text(
                            item["price_fmt"],
                            weight="bold",
                            size="2",
                            color="#0D0C22",
                            style={"fontFamily": "'IBM Plex Mono', monospace"},
                        ),
                        padding_x=rx.cond(price_changed, "6px", "0px"),
                        border_radius="999px",
                        background=rx.cond(price_changed, "#FEF3C7", "transparent"),
                        display="inline-block",
                    ),
                    rx.text(f"per {item['unit_of_measure']}", size="1", color="#6E6D7A"),
                    spacing="0",
                    align="start",
                ),
                loading=is_edit_busy,
            ),
        ),
        rx.table.cell(
            rx.vstack(
                rx.hstack(
                    rx.icon_button(
                        rx.icon("minus", size=12),
                        size="1",
                        radius="full",
                        variant="outline",
                        color_scheme="gray",
                        title="Quick deduct 1 (logged)",
                        on_click=InventoryState.quick_adjust_stock(item["id"], -1),
                        disabled=is_stock_busy | (item["stock"] <= 0),
                        cursor="pointer",
                    ),
                    rx.skeleton(
                        rx.box(
                            rx.text(
                                item["stock"],
                                weight="bold",
                                size="2",
                                text_align="center",
                                color=rx.cond(stock_changed, "#059669", "#0D0C22"),
                                style={"fontFamily": "'IBM Plex Mono', monospace"},
                            ),
                            min_width="34px",
                            padding_x="5px",
                            padding_y="1px",
                            border_radius="999px",
                            background=rx.cond(stock_changed, "#D1FAE5", "transparent"),
                        ),
                        loading=is_stock_busy,
                    ),
                    rx.icon_button(
                        rx.icon("plus", size=12),
                        size="1",
                        radius="full",
                        variant="soft",
                        color_scheme="jade",
                        title="Quick restock +1 (logged)",
                        on_click=InventoryState.quick_adjust_stock(item["id"], 1),
                        disabled=is_stock_busy,
                        cursor="pointer",
                    ),
                    rx.button(
                        "+10",
                        size="1",
                        radius="full",
                        variant="outline",
                        color_scheme="gray",
                        title="Quick restock +10 (logged)",
                        on_click=InventoryState.quick_adjust_stock(item["id"], 10),
                        disabled=is_stock_busy,
                        cursor="pointer",
                    ),
                    spacing="1",
                    align="center",
                ),
                rx.text(
                    f"Reorder ≤ {item['low_stock_threshold']} • Max ≥ {item['over_stock_threshold']}",
                    font_size="10px",
                    color="#6E6D7A",
                    style={"fontFamily": "'IBM Plex Mono', monospace"},
                ),
                spacing="1",
                align="start",
            )
        ),
        rx.table.cell(
            rx.skeleton(
                rx.box(
                    stock_status_badge(item),
                    display="inline-flex",
                    border_radius="999px",
                    box_shadow=rx.cond(
                        tag_changed, "0 0 0 2px rgba(234, 76, 137, 0.5)", "none"
                    ),
                ),
                loading=is_tag_busy,
            )
        ),
        rx.table.cell(
            rx.hstack(
                rx.button(
                    rx.icon("sliders-horizontal", size=12),
                    "Adjust",
                    size="1",
                    radius="full",
                    variant="soft",
                    color_scheme="crimson",
                    title="Log structured stock IN/OUT adjustment",
                    on_click=InventoryState.open_adjust_modal(item),
                    cursor="pointer",
                ),
                rx.button(
                    rx.icon("pencil", size=12),
                    "Edit",
                    size="1",
                    radius="full",
                    variant="outline",
                    color_scheme="gray",
                    loading=is_edit_busy,
                    on_click=InventoryState.open_edit_modal(item),
                    cursor="pointer",
                ),
                rx.icon_button(
                    rx.icon("archive", size=12),
                    size="1",
                    radius="full",
                    variant="soft",
                    color_scheme="amber",
                    title="Archive SKU",
                    loading=is_archive_busy,
                    disabled=is_archive_busy,
                    on_click=InventoryState.archive_item(item["id"]),
                    cursor="pointer",
                ),
                rx.icon_button(
                    rx.icon("trash-2", size=12),
                    size="1",
                    radius="full",
                    variant="soft",
                    color_scheme="crimson",
                    title="Move to Trash",
                    loading=is_trash_busy,
                    disabled=is_trash_busy,
                    on_click=InventoryState.move_item_to_trash(item["id"]),
                    cursor="pointer",
                ),
                spacing="1",
            )
        ),
        align="center",
    )


def _inventory_management_section() -> rx.Component:
    return rx.box(
        rx.box(
            rx.vstack(
                rx.flex(
                    _clearable_search_input(
                        "Search SKU, bin, supplier, item...",
                        InventoryState.search_query,
                        InventoryState.set_search_query,
                        InventoryState.clear_search_query,
                        max_w="330px",
                    ),
                    rx.hstack(
                        rx.select(
                            CATEGORIES,
                            value=InventoryState.selected_category,
                            on_change=InventoryState.set_selected_category,
                            radius="full",
                        ),
                        rx.select(
                            INV_SORT_OPTIONS,
                            value=InventoryState.inv_sort_by,
                            on_change=InventoryState.set_inv_sort_by,
                            radius="full",
                        ),
                        rx.spacer(),
                        _select_mode_toggle_button(),
                        rx.button(
                            rx.icon("sliders-horizontal", size=13),
                            "Log Adjustment",
                            size="2",
                            radius="full",
                            variant="soft",
                            color_scheme="crimson",
                            on_click=InventoryState.open_adjust_modal_general,
                            cursor="pointer",
                        ),
                        rx.button(
                            rx.icon("download", size=13),
                            "CSV",
                            size="2",
                            radius="full",
                            variant="outline",
                            color_scheme="gray",
                            on_click=InventoryState.export_inventory_csv,
                            cursor="pointer",
                        ),
                        rx.button(
                            rx.icon("plus", size=14),
                            "Add SKU",
                            size="2",
                            radius="full",
                            style={
                                "background": "#0D0C22",
                                "color": "#FFFFFF",
                                "fontWeight": "bold",
                                "cursor": "pointer",
                            },
                            on_click=InventoryState.open_create_modal,
                        ),
                        width=rx.breakpoints(initial="100%", md="auto"),
                        flex=rx.breakpoints(initial="none", md="1"),
                        align="center",
                        spacing="2",
                        wrap="wrap",
                    ),
                    direction=rx.breakpoints(initial="column", md="row"),
                    align=rx.breakpoints(initial="stretch", md="center"),
                    gap="3",
                    width="100%",
                ),
                rx.hstack(
                    rx.foreach(STOCK_FILTERS, _stock_filter_tab),
                    spacing="2",
                    wrap="wrap",
                    width="100%",
                ),
                spacing="3",
                width="100%",
            ),
            padding="16px 20px",
            background="#FFFFFF",
            border_bottom="1px solid #F3F3F6",
            width="100%",
        ),
        _bulk_action_bar("inventory"),
        rx.cond(
            InventoryState.show_initial_skeleton,
            inventory_table_skeleton(6),
            rx.cond(
                InventoryState.paginated_filtered_items.length() > 0,
                rx.vstack(
                    rx.box(
                        rx.table.root(
                            rx.table.header(
                                rx.table.row(
                                    _select_all_header_cell(),
                                    rx.table.column_header_cell("Item & SKU"),
                                    rx.table.column_header_cell("Bin & Supplier"),
                                    rx.table.column_header_cell("Wholesale Price"),
                                    rx.table.column_header_cell("On-Hand Stock"),
                                    rx.table.column_header_cell("Health"),
                                    rx.table.column_header_cell("Actions"),
                                ),
                                style={"background": "#F8F7F4"},
                            ),
                            rx.table.body(
                                rx.foreach(
                                    InventoryState.paginated_filtered_items,
                                    _render_inventory_row,
                                )
                            ),
                            width="100%",
                            min_width="860px",
                        ),
                        width="100%",
                        overflow_x="auto",
                    ),
                    pagination_bar(
                        InventoryState.inv_page,
                        InventoryState.inv_total_pages,
                        InventoryState.prev_inv_page,
                        InventoryState.next_inv_page,
                    ),
                    spacing="1",
                    width="100%",
                ),
                rx.center(
                    rx.vstack(
                        rx.center(
                            rx.icon("package-search", size=28, color="#EA4C89"),
                            width="52px",
                            height="52px",
                            border_radius="999px",
                            background="#FDF2F8",
                        ),
                        rx.text("No matching SKUs found", weight="bold", color="#0D0C22"),
                        spacing="2",
                        align="center",
                        padding="48px",
                    ),
                    width="100%",
                ),
            ),
        ),
        border_radius="18px",
        background="#FFFFFF",
        border="1px solid #E7E7E9",
        box_shadow="0 4px 24px rgba(13, 12, 34, 0.04)",
        overflow="hidden",
        width="100%",
    )


def _movement_type_filter_tab(label: str) -> rx.Component:
    selected = InventoryState.movement_type_filter == label
    count = rx.match(
        label,
        ("IN", InventoryState.movements_in_count),
        ("OUT", InventoryState.movements_out_count),
        InventoryState.total_movements_count,
    )
    return rx.button(
        f"{label} ({count})",
        size="1",
        radius="full",
        on_click=InventoryState.set_movement_type_filter(label),
        style=rx.cond(
            selected,
            {
                "background": "#0D0C22",
                "color": "#FFFFFF",
                "fontWeight": "bold",
                "cursor": "pointer",
            },
            {
                "background": "#FFFFFF",
                "color": "#3D3D4E",
                "border": "1px solid #E7E7E9",
                "cursor": "pointer",
            },
        ),
    )


def _render_stock_movement_row(mv: StockMovementRecord) -> rx.Component:
    is_in = mv["movement_type"] == "IN"
    is_out = mv["movement_type"] == "OUT"
    return rx.table.row(
        rx.table.cell(
            rx.vstack(
                rx.text(mv["created_at_fmt"], size="1", weight="medium", color="#0D0C22"),
                rx.text(mv["created_at_ago"], size="1", color="#6E6D7A"),
                spacing="0",
                align="start",
            )
        ),
        rx.table.cell(
            rx.cond(
                is_in,
                rx.badge(
                    rx.hstack(rx.icon("arrow-down-left", size=12), rx.text("IN"), spacing="1", align="center"),
                    color_scheme="jade",
                    variant="soft",
                    radius="full",
                    size="1",
                ),
                rx.cond(
                    is_out,
                    rx.badge(
                        rx.hstack(rx.icon("arrow-up-right", size=12), rx.text("OUT"), spacing="1", align="center"),
                        color_scheme="crimson",
                        variant="soft",
                        radius="full",
                        size="1",
                    ),
                    rx.badge("ADJUST", color_scheme="gray", variant="soft", radius="full", size="1"),
                ),
            )
        ),
        rx.table.cell(
            rx.vstack(
                rx.text(mv["item_name"], size="2", weight="bold", color="#0D0C22"),
                rx.text(
                    mv["sku"],
                    size="1",
                    color="#EA4C89",
                    style={"fontFamily": "'IBM Plex Mono', monospace"},
                ),
                spacing="0",
                align="start",
            )
        ),
        rx.table.cell(
            rx.vstack(
                rx.text(
                    mv["quantity_delta_fmt"],
                    size="3",
                    weight="bold",
                    color=rx.cond(is_in, "#059669", rx.cond(is_out, "#E11D48", "#3D3D4E")),
                    style={"fontFamily": "'IBM Plex Mono', monospace"},
                ),
                rx.text(
                    f"{mv['previous_stock']} → {mv['new_stock']}",
                    font_size="11px",
                    color="#6E6D7A",
                    style={"fontFamily": "'IBM Plex Mono', monospace"},
                ),
                spacing="0",
                align="start",
            )
        ),
        rx.table.cell(
            rx.vstack(
                rx.text(mv["reason"], size="2", weight="medium", color="#0D0C22"),
                rx.box(
                    rx.text(
                        mv["reference_code"],
                        font_size="10px",
                        weight="bold",
                        color="#3D3D4E",
                        style={"fontFamily": "'IBM Plex Mono', monospace"},
                    ),
                    padding_x="8px",
                    padding_y="2px",
                    border_radius="999px",
                    background="#F8F7F4",
                    border="1px solid #E7E7E9",
                    display="inline-block",
                ),
                spacing="1",
                align="start",
            )
        ),
        rx.table.cell(
            rx.vstack(
                rx.text(
                    f"@{mv['actor_name']}",
                    size="1",
                    weight="bold",
                    color="#0D0C22",
                    style={"fontFamily": "'IBM Plex Mono', monospace"},
                ),
                rx.text(
                    rx.cond(mv["notes"] != "", mv["notes"], "—"),
                    size="1",
                    color="#6E6D7A",
                    max_width="240px",
                ),
                spacing="0",
                align="start",
            )
        ),
        align="center",
    )


def _stock_ledger_section() -> rx.Component:
    """Dedicated Stock Movement & Adjustment Audit Log Table."""
    return rx.box(
        rx.box(
            rx.vstack(
                rx.flex(
                    _clearable_search_input(
                        "Search SKU, reason, PO #, actor, notes...",
                        InventoryState.movement_search_query,
                        InventoryState.set_movement_search_query,
                        InventoryState.clear_movement_search_query,
                        max_w="360px",
                    ),
                    rx.hstack(
                        rx.spacer(),
                        rx.button(
                            rx.icon("download", size=13),
                            "Export Ledger CSV",
                            size="2",
                            radius="full",
                            variant="outline",
                            color_scheme="gray",
                            on_click=InventoryState.export_stock_movements_csv,
                            cursor="pointer",
                        ),
                        rx.button(
                            rx.icon("sliders-horizontal", size=14),
                            "Log Stock Adjustment",
                            size="2",
                            radius="full",
                            style={
                                "background": "#EA4C89",
                                "color": "#FFFFFF",
                                "fontWeight": "bold",
                                "cursor": "pointer",
                            },
                            on_click=InventoryState.open_adjust_modal_general,
                        ),
                        width=rx.breakpoints(initial="100%", md="auto"),
                        flex=rx.breakpoints(initial="none", md="1"),
                        align="center",
                        spacing="2",
                        wrap="wrap",
                    ),
                    direction=rx.breakpoints(initial="column", md="row"),
                    align=rx.breakpoints(initial="stretch", md="center"),
                    gap="3",
                    width="100%",
                ),
                rx.hstack(
                    rx.foreach(MOVEMENT_TYPE_FILTERS, _movement_type_filter_tab),
                    spacing="2",
                    wrap="wrap",
                    width="100%",
                ),
                spacing="3",
                width="100%",
            ),
            padding="16px 20px",
            background="#FFFFFF",
            border_bottom="1px solid #F3F3F6",
            width="100%",
        ),
        rx.cond(
            InventoryState.show_initial_skeleton,
            inventory_table_skeleton(6),
            rx.cond(
                InventoryState.paginated_stock_movements.length() > 0,
                rx.vstack(
                    rx.box(
                        rx.table.root(
                            rx.table.header(
                                rx.table.row(
                                    rx.table.column_header_cell("Timestamp"),
                                    rx.table.column_header_cell("Type"),
                                    rx.table.column_header_cell("SKU & Item"),
                                    rx.table.column_header_cell("Delta & Balance"),
                                    rx.table.column_header_cell("Reason & Ref #"),
                                    rx.table.column_header_cell("Actor & Audit Notes"),
                                ),
                                style={"background": "#F8F7F4"},
                            ),
                            rx.table.body(
                                rx.foreach(
                                    InventoryState.paginated_stock_movements,
                                    _render_stock_movement_row,
                                )
                            ),
                            width="100%",
                            min_width="860px",
                        ),
                        width="100%",
                        overflow_x="auto",
                    ),
                    pagination_bar(
                        InventoryState.movement_page,
                        InventoryState.movement_total_pages,
                        InventoryState.prev_movement_page,
                        InventoryState.next_movement_page,
                    ),
                    spacing="1",
                    width="100%",
                ),
                rx.center(
                    rx.vstack(
                        rx.center(
                            rx.icon("history", size=28, color="#EA4C89"),
                            width="52px",
                            height="52px",
                            border_radius="999px",
                            background="#FDF2F8",
                        ),
                        rx.text("No stock movements match filter", weight="bold", color="#0D0C22"),
                        rx.text(
                            "Every Purchase Order deduction, cancellation, restock, and manual adjustment appears here.",
                            size="2",
                            color="#6E6D7A",
                            text_align="center",
                        ),
                        spacing="2",
                        align="center",
                        padding="48px",
                    ),
                    width="100%",
                ),
            ),
        ),
        border_radius="18px",
        background="#FFFFFF",
        border="1px solid #E7E7E9",
        box_shadow="0 4px 24px rgba(13, 12, 34, 0.04)",
        overflow="hidden",
        width="100%",
    )


def _render_archived_row(item: InventoryItem) -> rx.Component:
    is_busy = InventoryState.mutating_item_id == item["id"]
    is_restore_busy = is_busy & (InventoryState.mutating_item_action == "restore")
    is_edit_busy = is_busy & (InventoryState.mutating_item_action == "edit")
    is_trash_busy = is_busy & (
        (InventoryState.mutating_item_action == "trash")
        | (InventoryState.mutating_item_action == "delete")
    )
    status_changed = InventoryState.status_changed_ids.contains(item["id"])
    price_changed = InventoryState.price_changed_ids.contains(item["id"])
    stock_changed = InventoryState.stock_changed_ids.contains(item["id"])

    return rx.table.row(
        _item_select_cell(item["id"]),
        rx.table.cell(
            rx.hstack(
                rx.image(
                    src=item["image_url"],
                    width="46px",
                    height="38px",
                    border_radius="10px",
                    object_fit="cover",
                    opacity="0.72",
                ),
                rx.vstack(
                    rx.text(item["name"], weight="bold", size="2", color="#3D3D4E"),
                    rx.text(
                        f"{item['sku']} • BIN {item['warehouse_bin']}",
                        size="1",
                        color="#6E6D7A",
                        style={"fontFamily": "'IBM Plex Mono', monospace"},
                    ),
                    spacing="0",
                ),
                spacing="3",
                align="center",
            )
        ),
        rx.table.cell(category_badge(item["category"])),
        rx.table.cell(
            rx.box(
                rx.text(
                    item["price_fmt"],
                    weight="bold",
                    size="2",
                    color="#0D0C22",
                    style={"fontFamily": "'IBM Plex Mono', monospace"},
                ),
                padding_x=rx.cond(price_changed, "6px", "0px"),
                border_radius="999px",
                background=rx.cond(price_changed, "#FEF3C7", "transparent"),
                display="inline-block",
            ),
        ),
        rx.table.cell(
            rx.vstack(
                rx.text(
                    f"{item['stock']} units",
                    weight="bold",
                    size="2",
                    color=rx.cond(stock_changed, "#059669", "#3D3D4E"),
                    style={"fontFamily": "'IBM Plex Mono', monospace"},
                ),
                rx.text(item["supplier_name"], size="1", color="#6E6D7A"),
                spacing="0",
                align="start",
            )
        ),
        rx.table.cell(stock_status_badge(item)),
        rx.table.cell(
            rx.skeleton(
                rx.box(
                    item_active_badge(item),
                    display="inline-flex",
                    border_radius="999px",
                    box_shadow=rx.cond(
                        status_changed, "0 0 0 2px rgba(217, 119, 6, 0.55)", "none"
                    ),
                ),
                loading=is_restore_busy,
            )
        ),
        rx.table.cell(
            rx.hstack(
                rx.button(
                    rx.icon("archive-restore", size=12),
                    "Restore",
                    size="1",
                    radius="full",
                    variant="soft",
                    color_scheme="jade",
                    loading=is_restore_busy,
                    disabled=is_restore_busy,
                    on_click=InventoryState.restore_item(item["id"]),
                    cursor="pointer",
                ),
                rx.button(
                    rx.icon("pencil", size=12),
                    "Edit",
                    size="1",
                    radius="full",
                    variant="outline",
                    color_scheme="gray",
                    loading=is_edit_busy,
                    on_click=InventoryState.open_edit_modal(item),
                    cursor="pointer",
                ),
                rx.icon_button(
                    rx.icon("trash-2", size=12),
                    size="1",
                    radius="full",
                    variant="soft",
                    color_scheme="crimson",
                    title="Move to Trash",
                    loading=is_trash_busy,
                    disabled=is_trash_busy,
                    on_click=InventoryState.move_item_to_trash(item["id"]),
                    cursor="pointer",
                ),
                spacing="2",
            )
        ),
        align="center",
    )


def _archived_inventory_section() -> rx.Component:
    return rx.box(
        rx.box(
            rx.flex(
                _clearable_search_input(
                    "Search archived SKUs, bins, suppliers...",
                    InventoryState.archive_search_query,
                    InventoryState.set_archive_search_query,
                    InventoryState.clear_archive_search_query,
                    icon_color="#D97706",
                    max_w="340px",
                ),
                rx.hstack(
                    rx.select(
                        CATEGORIES,
                        value=InventoryState.archive_category,
                        on_change=InventoryState.set_archive_category,
                        radius="full",
                    ),
                    rx.spacer(),
                    _select_mode_toggle_button(),
                    rx.badge(
                        f"{InventoryState.archived_sku_count} Archived",
                        color_scheme="amber",
                        variant="soft",
                        radius="full",
                        size="2",
                    ),
                    width=rx.breakpoints(initial="100%", md="auto"),
                    flex=rx.breakpoints(initial="none", md="1"),
                    align="center",
                    spacing="2",
                ),
                direction=rx.breakpoints(initial="column", md="row"),
                align=rx.breakpoints(initial="stretch", md="center"),
                gap="3",
                width="100%",
            ),
            padding="16px 20px",
            background="#FFFFFF",
            border_bottom="1px solid #F3F3F6",
            width="100%",
        ),
        _bulk_action_bar("archive"),
        rx.cond(
            InventoryState.show_initial_skeleton,
            inventory_table_skeleton(4),
            rx.cond(
                InventoryState.paginated_archived_items.length() > 0,
                rx.vstack(
                    rx.box(
                        rx.table.root(
                            rx.table.header(
                                rx.table.row(
                                    _select_all_header_cell(),
                                    rx.table.column_header_cell("Item & Bin"),
                                    rx.table.column_header_cell("Category"),
                                    rx.table.column_header_cell("Wholesale Price"),
                                    rx.table.column_header_cell("Last Stock"),
                                    rx.table.column_header_cell("Health"),
                                    rx.table.column_header_cell("Status"),
                                    rx.table.column_header_cell("Actions"),
                                ),
                                style={"background": "#F8F7F4"},
                            ),
                            rx.table.body(
                                rx.foreach(
                                    InventoryState.paginated_archived_items,
                                    _render_archived_row,
                                )
                            ),
                            width="100%",
                            min_width="760px",
                        ),
                        width="100%",
                        overflow_x="auto",
                    ),
                    pagination_bar(
                        InventoryState.archive_page,
                        InventoryState.archive_total_pages,
                        InventoryState.prev_archive_page,
                        InventoryState.next_archive_page,
                    ),
                    spacing="1",
                    width="100%",
                ),
                rx.center(
                    rx.vstack(
                        rx.center(
                            rx.icon("archive", size=28, color="#D97706"),
                            width="52px",
                            height="52px",
                            border_radius="999px",
                            background="#FEF3C7",
                        ),
                        rx.text("No archived SKUs", weight="bold", color="#0D0C22"),
                        rx.text(
                            "Archived SKUs hidden from the buyer catalog appear here.",
                            size="2",
                            color="#6E6D7A",
                            text_align="center",
                        ),
                        spacing="2",
                        align="center",
                        padding="48px",
                    ),
                    width="100%",
                ),
            ),
        ),
        border_radius="18px",
        background="#FFFFFF",
        border="1px solid #E7E7E9",
        box_shadow="0 4px 24px rgba(13, 12, 34, 0.04)",
        overflow="hidden",
        width="100%",
    )


def _order_status_filter_tab(status_label: str) -> rx.Component:
    selected = InventoryState.order_status_filter == status_label
    count = rx.match(
        status_label,
        ("Pending", InventoryState.pending_orders_count),
        ("Processing", InventoryState.processing_orders_count),
        ("Completed", InventoryState.completed_orders_count),
        ("Cancelled", InventoryState.cancelled_orders_count),
        InventoryState.total_orders_count,
    )
    return rx.button(
        f"{status_label} ({count})",
        size="1",
        radius="full",
        on_click=InventoryState.set_order_status_filter(status_label),
        style=rx.cond(
            selected,
            {
                "background": "#0D0C22",
                "color": "#FFFFFF",
                "fontWeight": "bold",
                "cursor": "pointer",
            },
            {
                "background": "#FFFFFF",
                "color": "#3D3D4E",
                "border": "1px solid #E7E7E9",
                "cursor": "pointer",
            },
        ),
    )


def _render_admin_order_row(order: OrderRecord) -> rx.Component:
    is_busy = InventoryState.mutating_order_id == order["id"]
    is_status_busy = is_busy & (InventoryState.mutating_order_action == "status")
    is_trash_busy = is_busy & (
        (InventoryState.mutating_order_action == "trash")
        | (InventoryState.mutating_order_action == "delete")
    )
    status_changed = InventoryState.order_status_changed_ids.contains(order["id"])

    return rx.table.row(
        _order_select_cell(order["id"]),
        rx.table.cell(
            rx.vstack(
                rx.hstack(
                    rx.text(
                        order["order_number"],
                        weight="bold",
                        size="2",
                        color="#0D0C22",
                        style={"fontFamily": "'IBM Plex Mono', monospace"},
                        cursor="pointer",
                        _hover={"color": "#EA4C89"},
                        on_click=InventoryState.open_order_detail(order),
                    ),
                    rx.cond(
                        order["is_new_order"],
                        rx.badge("NEW", color_scheme="crimson", variant="solid", size="1", radius="full"),
                        rx.fragment(),
                    ),
                    spacing="2",
                    align="center",
                ),
                rx.hstack(
                    rx.icon("clock", size=11, color="#6E6D7A"),
                    rx.text(order["created_at_fmt"], size="1", color="#6E6D7A"),
                    rx.cond(
                        order["created_at_ago"] != "",
                        rx.text(
                            f"• {order['created_at_ago']}",
                            size="1",
                            color="#EA4C89",
                            weight="medium",
                        ),
                        rx.fragment(),
                    ),
                    spacing="1",
                    align="center",
                    wrap="wrap",
                ),
                spacing="1",
                align="start",
            )
        ),
        rx.table.cell(
            rx.vstack(
                rx.text(order["customer_name"], weight="bold", size="2", color="#0D0C22"),
                rx.text(order["customer_email"], size="1", color="#6E6D7A"),
                rx.hstack(
                    rx.icon("map-pin", size=11, color="#EA4C89"),
                    rx.text(order["delivery_location"], size="1", color="#3D3D4E"),
                    spacing="1",
                    align="center",
                ),
                spacing="0",
            )
        ),
        rx.table.cell(
            rx.vstack(
                rx.text(order["items_summary"], size="2", color="#3D3D4E", max_width="320px"),
                rx.badge(
                    order["payment_method"],
                    color_scheme="iris",
                    variant="soft",
                    radius="full",
                    size="1",
                ),
                spacing="1",
                align="start",
            )
        ),
        rx.table.cell(
            rx.text(
                order["total_amount_fmt"],
                weight="bold",
                size="2",
                color="#0D0C22",
                style={"fontFamily": "'IBM Plex Mono', monospace"},
            ),
        ),
        rx.table.cell(
            rx.skeleton(
                rx.box(
                    order_status_badge(order),
                    display="inline-flex",
                    border_radius="999px",
                    box_shadow=rx.cond(
                        status_changed, "0 0 0 2px rgba(234, 76, 137, 0.5)", "none"
                    ),
                ),
                loading=is_status_busy,
            )
        ),
        rx.table.cell(
            rx.hstack(
                rx.match(
                    order["status"],
                    (
                        "Pending",
                        rx.hstack(
                            rx.button(
                                rx.icon("play", size=12),
                                "Approve",
                                size="1",
                                radius="full",
                                variant="soft",
                                color_scheme="iris",
                                loading=is_status_busy
                                & (InventoryState.mutating_order_target_status == "Processing"),
                                disabled=is_busy,
                                on_click=InventoryState.change_order_status(order["id"], "Processing"),
                                cursor="pointer",
                            ),
                            rx.button(
                                rx.icon("ban", size=12),
                                "Cancel",
                                size="1",
                                radius="full",
                                variant="soft",
                                color_scheme="crimson",
                                loading=is_status_busy
                                & (InventoryState.mutating_order_target_status == "Cancelled"),
                                disabled=is_busy,
                                on_click=InventoryState.change_order_status(order["id"], "Cancelled"),
                                cursor="pointer",
                            ),
                            spacing="1",
                            align="center",
                        ),
                    ),
                    (
                        "Processing",
                        rx.hstack(
                            rx.button(
                                rx.icon("check-check", size=12),
                                "Fulfill",
                                size="1",
                                radius="full",
                                variant="soft",
                                color_scheme="jade",
                                loading=is_status_busy
                                & (InventoryState.mutating_order_target_status == "Completed"),
                                disabled=is_busy,
                                on_click=InventoryState.change_order_status(order["id"], "Completed"),
                                cursor="pointer",
                            ),
                            rx.button(
                                rx.icon("ban", size=12),
                                "Cancel",
                                size="1",
                                radius="full",
                                variant="soft",
                                color_scheme="crimson",
                                loading=is_status_busy
                                & (InventoryState.mutating_order_target_status == "Cancelled"),
                                disabled=is_busy,
                                on_click=InventoryState.change_order_status(order["id"], "Cancelled"),
                                cursor="pointer",
                            ),
                            spacing="1",
                            align="center",
                        ),
                    ),
                    (
                        "Completed",
                        rx.badge(
                            rx.hstack(
                                rx.icon("shield-check", size=11),
                                rx.text("Settled"),
                                spacing="1",
                                align="center",
                            ),
                            color_scheme="jade",
                            variant="outline",
                            radius="full",
                            size="1",
                        ),
                    ),
                    (
                        "Cancelled",
                        rx.button(
                            rx.icon("rotate-ccw", size=12),
                            "Reopen",
                            size="1",
                            radius="full",
                            variant="soft",
                            color_scheme="amber",
                            loading=is_status_busy
                            & (InventoryState.mutating_order_target_status == "Pending"),
                            disabled=is_busy,
                            on_click=InventoryState.change_order_status(order["id"], "Pending"),
                            cursor="pointer",
                        ),
                    ),
                    rx.fragment(),
                ),
                rx.icon_button(
                    rx.icon("trash-2", size=12),
                    size="1",
                    radius="full",
                    variant="soft",
                    color_scheme="crimson",
                    title="Move to Trash",
                    loading=is_trash_busy,
                    disabled=is_trash_busy,
                    on_click=InventoryState.move_order_to_trash(order["id"]),
                    cursor="pointer",
                ),
                spacing="2",
                align="center",
            )
        ),
        align="center",
    )


def _orders_management_section() -> rx.Component:
    return rx.box(
        rx.box(
            rx.vstack(
                rx.flex(
                    _clearable_search_input(
                        "Search PO #, buyer, settlement terms, address...",
                        InventoryState.order_search_query,
                        InventoryState.set_order_search_query,
                        InventoryState.clear_order_search_query,
                        max_w="360px",
                    ),
                    rx.hstack(
                        rx.select(
                            ORDER_SORT_OPTIONS,
                            value=InventoryState.order_sort_by,
                            on_change=InventoryState.set_order_sort_by,
                            radius="full",
                        ),
                        rx.spacer(),
                        _select_mode_toggle_button(),
                        rx.button(
                            rx.icon("download", size=13),
                            "Export POs CSV",
                            size="2",
                            radius="full",
                            variant="outline",
                            color_scheme="gray",
                            on_click=InventoryState.export_orders_csv,
                            cursor="pointer",
                        ),
                        width=rx.breakpoints(initial="100%", md="auto"),
                        flex=rx.breakpoints(initial="none", md="1"),
                        align="center",
                        spacing="2",
                        wrap="wrap",
                    ),
                    direction=rx.breakpoints(initial="column", md="row"),
                    align=rx.breakpoints(initial="stretch", md="center"),
                    gap="3",
                    width="100%",
                ),
                rx.hstack(
                    rx.foreach(ORDER_STATUS_FILTERS, _order_status_filter_tab),
                    spacing="2",
                    wrap="wrap",
                    width="100%",
                ),
                spacing="3",
                width="100%",
            ),
            padding="16px 20px",
            background="#FFFFFF",
            border_bottom="1px solid #F3F3F6",
            width="100%",
        ),
        _bulk_action_bar("orders"),
        rx.cond(
            InventoryState.show_initial_skeleton,
            admin_orders_table_skeleton(5),
            rx.cond(
                InventoryState.paginated_admin_orders.length() > 0,
                rx.vstack(
                    rx.box(
                        rx.table.root(
                            rx.table.header(
                                rx.table.row(
                                    _select_all_header_cell(),
                                    rx.table.column_header_cell("PO Number"),
                                    rx.table.column_header_cell("Buyer & Destination"),
                                    rx.table.column_header_cell("Line Items & Terms"),
                                    rx.table.column_header_cell("Invoice Total"),
                                    rx.table.column_header_cell("Status"),
                                    rx.table.column_header_cell("Fulfillment"),
                                ),
                                style={"background": "#F8F7F4"},
                            ),
                            rx.table.body(
                                rx.foreach(
                                    InventoryState.paginated_admin_orders,
                                    _render_admin_order_row,
                                )
                            ),
                            width="100%",
                            min_width="860px",
                        ),
                        width="100%",
                        overflow_x="auto",
                    ),
                    pagination_bar(
                        InventoryState.admin_order_page,
                        InventoryState.admin_order_total_pages,
                        InventoryState.prev_admin_order_page,
                        InventoryState.next_admin_order_page,
                    ),
                    spacing="1",
                    width="100%",
                ),
                rx.center(
                    rx.text("No matching Purchase Orders found", color="#6E6D7A", padding="48px"),
                    width="100%",
                ),
            ),
        ),
        border_radius="18px",
        background="#FFFFFF",
        border="1px solid #E7E7E9",
        box_shadow="0 4px 24px rgba(13, 12, 34, 0.04)",
        overflow="hidden",
        width="100%",
    )


def _render_active_cart_row(cart_rec: ActiveCartSummary) -> rx.Component:
    is_updated = InventoryState.active_cart_changed_user_ids.contains(cart_rec["user_id"])
    return rx.table.row(
        rx.table.cell(
            rx.vstack(
                rx.text(cart_rec["full_name"], weight="bold", size="2", color="#0D0C22"),
                rx.text(
                    f"@{cart_rec['username']} • {cart_rec['email']}",
                    size="1",
                    color="#6E6D7A",
                ),
                rx.hstack(
                    rx.icon("map-pin", size=11, color="#EA4C89"),
                    rx.text(cart_rec["delivery_location"], size="1", color="#3D3D4E"),
                    spacing="1",
                    align="center",
                ),
                spacing="0",
            )
        ),
        rx.table.cell(
            rx.text(cart_rec["items_summary"], size="2", color="#3D3D4E", max_width="360px"),
        ),
        rx.table.cell(
            rx.box(
                rx.text(
                    f"{cart_rec['total_items']} units",
                    weight="bold",
                    size="2",
                    color=rx.cond(is_updated, "#EA4C89", "#0D0C22"),
                    style={"fontFamily": "'IBM Plex Mono', monospace"},
                ),
                padding_x=rx.cond(is_updated, "6px", "0px"),
                border_radius="999px",
                background=rx.cond(is_updated, "#FDF2F8", "transparent"),
                display="inline-block",
            )
        ),
        rx.table.cell(
            rx.box(
                rx.text(
                    cart_rec["total_amount_fmt"],
                    weight="bold",
                    size="2",
                    color="#0D0C22",
                    style={"fontFamily": "'IBM Plex Mono', monospace"},
                ),
                padding_x=rx.cond(is_updated, "6px", "0px"),
                border_radius="999px",
                background=rx.cond(is_updated, "#FEF3C7", "transparent"),
                display="inline-block",
            )
        ),
        rx.table.cell(
            rx.badge("Draft Unsubmitted", color_scheme="amber", variant="soft", radius="full", size="1")
        ),
        rx.table.cell(
            rx.text(cart_rec["updated_at_fmt"], size="1", color="#6E6D7A"),
        ),
        align="center",
    )


def _active_carts_section() -> rx.Component:
    return rx.box(
        rx.box(
            rx.flex(
                _clearable_search_input(
                    "Search buyer account, email, or draft SKU...",
                    InventoryState.active_cart_search_query,
                    InventoryState.set_active_cart_search_query,
                    InventoryState.clear_active_cart_search_query,
                    max_w="360px",
                ),
                rx.spacer(),
                rx.hstack(
                    rx.badge(
                        f"{InventoryState.active_carts_count} Open Draft POs",
                        color_scheme="amber",
                        variant="soft",
                        radius="full",
                        size="2",
                    ),
                    rx.badge(
                        f"Pipeline {InventoryState.active_carts_total_value_fmt}",
                        color_scheme="jade",
                        variant="soft",
                        radius="full",
                        size="2",
                    ),
                    spacing="2",
                    align="center",
                    wrap="wrap",
                ),
                direction=rx.breakpoints(initial="column", md="row"),
                align=rx.breakpoints(initial="stretch", md="center"),
                gap="3",
                width="100%",
            ),
            padding="16px 20px",
            background="#FFFFFF",
            border_bottom="1px solid #F3F3F6",
            width="100%",
        ),
        rx.cond(
            InventoryState.show_initial_skeleton,
            active_carts_table_skeleton(4),
            rx.cond(
                InventoryState.paginated_active_carts.length() > 0,
                rx.vstack(
                    rx.box(
                        rx.table.root(
                            rx.table.header(
                                rx.table.row(
                                    rx.table.column_header_cell("Buyer Account"),
                                    rx.table.column_header_cell("Draft Line Items"),
                                    rx.table.column_header_cell("Units"),
                                    rx.table.column_header_cell("Est. PO Value"),
                                    rx.table.column_header_cell("Stage"),
                                    rx.table.column_header_cell("Last Modified"),
                                ),
                                style={"background": "#F8F7F4"},
                            ),
                            rx.table.body(
                                rx.foreach(
                                    InventoryState.paginated_active_carts,
                                    _render_active_cart_row,
                                )
                            ),
                            width="100%",
                            min_width="780px",
                        ),
                        width="100%",
                        overflow_x="auto",
                    ),
                    pagination_bar(
                        InventoryState.active_cart_page,
                        InventoryState.active_cart_total_pages,
                        InventoryState.prev_active_cart_page,
                        InventoryState.next_active_cart_page,
                    ),
                    spacing="1",
                    width="100%",
                ),
                rx.center(
                    rx.vstack(
                        rx.center(
                            rx.icon("clipboard-list", size=28, color="#EA4C89"),
                            width="52px",
                            height="52px",
                            border_radius="999px",
                            background="#FDF2F8",
                        ),
                        rx.text("No active draft Purchase Orders", weight="bold", color="#0D0C22"),
                        rx.text(
                            "Buyers assembling wholesale POs prior to submission appear here live.",
                            size="2",
                            color="#6E6D7A",
                            text_align="center",
                        ),
                        spacing="2",
                        align="center",
                        padding="48px",
                    ),
                    width="100%",
                ),
            ),
        ),
        border_radius="18px",
        background="#FFFFFF",
        border="1px solid #E7E7E9",
        box_shadow="0 4px 24px rgba(13, 12, 34, 0.04)",
        overflow="hidden",
        width="100%",
    )


def _render_trashed_item_row(item: InventoryItem) -> rx.Component:
    is_busy = InventoryState.mutating_item_id == item["id"]
    is_restore_busy = is_busy & (InventoryState.mutating_item_action == "restore")
    is_delete_busy = is_busy & (InventoryState.mutating_item_action == "delete")

    return rx.table.row(
        _item_select_cell(item["id"]),
        rx.table.cell(
            rx.hstack(
                rx.image(
                    src=item["image_url"],
                    width="46px",
                    height="38px",
                    border_radius="10px",
                    object_fit="cover",
                    opacity="0.65",
                ),
                rx.vstack(
                    rx.text(item["name"], weight="bold", size="2", color="#3D3D4E"),
                    rx.text(
                        f"{item['sku']} • BIN {item['warehouse_bin']}",
                        size="1",
                        color="#6E6D7A",
                        style={"fontFamily": "'IBM Plex Mono', monospace"},
                    ),
                    spacing="0",
                ),
                spacing="3",
                align="center",
            )
        ),
        rx.table.cell(category_badge(item["category"])),
        rx.table.cell(
            rx.text(
                item["price_fmt"],
                weight="bold",
                size="2",
                color="#0D0C22",
                style={"fontFamily": "'IBM Plex Mono', monospace"},
            )
        ),
        rx.table.cell(
            rx.text(
                f"{item['stock']} units",
                size="2",
                color="#3D3D4E",
                style={"fontFamily": "'IBM Plex Mono', monospace"},
            )
        ),
        rx.table.cell(item_active_badge(item)),
        rx.table.cell(
            rx.hstack(
                rx.button(
                    rx.icon("rotate-ccw", size=12),
                    "Restore",
                    size="1",
                    radius="full",
                    variant="soft",
                    color_scheme="jade",
                    loading=is_restore_busy,
                    disabled=is_busy,
                    on_click=InventoryState.restore_trashed_item(item["id"]),
                    cursor="pointer",
                ),
                rx.icon_button(
                    rx.icon("trash-2", size=12),
                    size="1",
                    radius="full",
                    variant="solid",
                    color_scheme="crimson",
                    title="Delete Permanently",
                    loading=is_delete_busy,
                    disabled=is_busy,
                    on_click=InventoryState.confirm_delete_item(item),
                    cursor="pointer",
                ),
                spacing="2",
                align="center",
            )
        ),
        align="center",
    )


def _render_trashed_order_row(order: OrderRecord) -> rx.Component:
    is_busy = InventoryState.mutating_order_id == order["id"]
    is_restore_busy = is_busy & (InventoryState.mutating_order_action == "restore")
    is_delete_busy = is_busy & (InventoryState.mutating_order_action == "delete")

    return rx.table.row(
        _order_select_cell(order["id"]),
        rx.table.cell(
            rx.vstack(
                rx.text(
                    order["order_number"],
                    weight="bold",
                    size="2",
                    color="#3D3D4E",
                    style={"fontFamily": "'IBM Plex Mono', monospace"},
                    cursor="pointer",
                    _hover={"color": "#EA4C89"},
                    on_click=InventoryState.open_order_detail(order),
                ),
                rx.hstack(
                    rx.icon("clock", size=11, color="#6E6D7A"),
                    rx.text(order["created_at_fmt"], size="1", color="#6E6D7A"),
                    rx.cond(
                        order["created_at_ago"] != "",
                        rx.text(f"• {order['created_at_ago']}", size="1", color="#EA4C89"),
                        rx.fragment(),
                    ),
                    spacing="1",
                    align="center",
                    wrap="wrap",
                ),
                spacing="1",
                align="start",
            )
        ),
        rx.table.cell(
            rx.vstack(
                rx.text(order["customer_name"], weight="bold", size="2", color="#0D0C22"),
                rx.text(order["customer_email"], size="1", color="#6E6D7A"),
                spacing="0",
            )
        ),
        rx.table.cell(rx.text(order["items_summary"], size="2", color="#3D3D4E", max_width="300px")),
        rx.table.cell(
            rx.text(
                order["total_amount_fmt"],
                weight="bold",
                size="2",
                color="#0D0C22",
                style={"fontFamily": "'IBM Plex Mono', monospace"},
            )
        ),
        rx.table.cell(order_status_badge(order)),
        rx.table.cell(
            rx.hstack(
                rx.button(
                    rx.icon("rotate-ccw", size=12),
                    "Restore",
                    size="1",
                    radius="full",
                    variant="soft",
                    color_scheme="jade",
                    loading=is_restore_busy,
                    disabled=is_busy,
                    on_click=InventoryState.restore_trashed_order(order["id"]),
                    cursor="pointer",
                ),
                rx.icon_button(
                    rx.icon("trash-2", size=12),
                    size="1",
                    radius="full",
                    variant="solid",
                    color_scheme="crimson",
                    title="Delete Permanently",
                    loading=is_delete_busy,
                    disabled=is_busy,
                    on_click=InventoryState.confirm_delete_order(order),
                    cursor="pointer",
                ),
                spacing="2",
                align="center",
            )
        ),
        align="center",
    )


def _trash_bin_section() -> rx.Component:
    is_products = InventoryState.trash_sub_tab == "products"
    return rx.box(
        rx.box(
            rx.vstack(
                rx.flex(
                    _clearable_search_input(
                        "Search trashed SKUs or Purchase Orders...",
                        InventoryState.trash_search_query,
                        InventoryState.set_trash_search_query,
                        InventoryState.clear_trash_search_query,
                        icon_color="#E11D48",
                        max_w="360px",
                    ),
                    rx.hstack(
                        rx.spacer(),
                        _select_mode_toggle_button(),
                        rx.button(
                            rx.icon("trash-2", size=13),
                            "Empty Trash",
                            size="2",
                            radius="full",
                            variant="soft",
                            color_scheme="crimson",
                            disabled=InventoryState.total_trash_count == 0,
                            on_click=InventoryState.open_empty_trash_modal,
                            cursor="pointer",
                        ),
                        width=rx.breakpoints(initial="100%", md="auto"),
                        flex=rx.breakpoints(initial="none", md="1"),
                        align="center",
                        spacing="2",
                    ),
                    direction=rx.breakpoints(initial="column", md="row"),
                    align=rx.breakpoints(initial="stretch", md="center"),
                    gap="3",
                    width="100%",
                ),
                rx.hstack(
                    rx.button(
                        rx.icon("package", size=13),
                        f"SKUs ({InventoryState.trashed_items_count})",
                        size="1",
                        radius="full",
                        on_click=InventoryState.set_trash_sub_tab("products"),
                        style=rx.cond(
                            is_products,
                            {
                                "background": "#0D0C22",
                                "color": "#FFFFFF",
                                "fontWeight": "bold",
                                "cursor": "pointer",
                            },
                            {
                                "background": "#FFFFFF",
                                "color": "#3D3D4E",
                                "border": "1px solid #E7E7E9",
                                "cursor": "pointer",
                            },
                        ),
                    ),
                    rx.button(
                        rx.icon("file-text", size=13),
                        f"Purchase Orders ({InventoryState.trashed_orders_count})",
                        size="1",
                        radius="full",
                        on_click=InventoryState.set_trash_sub_tab("orders"),
                        style=rx.cond(
                            ~is_products,
                            {
                                "background": "#0D0C22",
                                "color": "#FFFFFF",
                                "fontWeight": "bold",
                                "cursor": "pointer",
                            },
                            {
                                "background": "#FFFFFF",
                                "color": "#3D3D4E",
                                "border": "1px solid #E7E7E9",
                                "cursor": "pointer",
                            },
                        ),
                    ),
                    spacing="2",
                    wrap="wrap",
                    width="100%",
                ),
                spacing="3",
                width="100%",
            ),
            padding="16px 20px",
            background="#FFFFFF",
            border_bottom="1px solid #F3F3F6",
            width="100%",
        ),
        rx.cond(
            is_products,
            _bulk_action_bar("trash_products"),
            _bulk_action_bar("trash_orders"),
        ),
        rx.cond(
            InventoryState.show_initial_skeleton,
            rx.cond(
                is_products,
                inventory_table_skeleton(4),
                admin_orders_table_skeleton(4),
            ),
            rx.cond(
                is_products,
                rx.cond(
                    InventoryState.paginated_trashed_items.length() > 0,
                    rx.vstack(
                        rx.box(
                            rx.table.root(
                                rx.table.header(
                                    rx.table.row(
                                        _select_all_header_cell(),
                                        rx.table.column_header_cell("Item & Bin"),
                                        rx.table.column_header_cell("Category"),
                                        rx.table.column_header_cell("Unit Price"),
                                        rx.table.column_header_cell("Stock"),
                                        rx.table.column_header_cell("Status"),
                                        rx.table.column_header_cell("Actions"),
                                    ),
                                    style={"background": "#F8F7F4"},
                                ),
                                rx.table.body(
                                    rx.foreach(
                                        InventoryState.paginated_trashed_items,
                                        _render_trashed_item_row,
                                    )
                                ),
                                width="100%",
                                min_width="720px",
                            ),
                            width="100%",
                            overflow_x="auto",
                        ),
                        pagination_bar(
                            InventoryState.trash_page,
                            InventoryState.trash_total_pages,
                            InventoryState.prev_trash_page,
                            InventoryState.next_trash_page,
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    rx.center(
                        rx.vstack(
                            rx.center(
                                rx.icon("trash-2", size=28, color="#EA4C89"),
                                width="52px",
                                height="52px",
                                border_radius="999px",
                                background="#FDF2F8",
                            ),
                            rx.text("No trashed SKUs", weight="bold", color="#0D0C22"),
                            rx.text(
                                "SKUs moved to Trash appear here safely prior to deletion.",
                                size="2",
                                color="#6E6D7A",
                                text_align="center",
                            ),
                            spacing="2",
                            align="center",
                            padding="48px",
                        ),
                        width="100%",
                    ),
                ),
                rx.cond(
                    InventoryState.paginated_trashed_orders.length() > 0,
                    rx.vstack(
                        rx.box(
                            rx.table.root(
                                rx.table.header(
                                    rx.table.row(
                                        _select_all_header_cell(),
                                        rx.table.column_header_cell("PO Number"),
                                        rx.table.column_header_cell("Buyer"),
                                        rx.table.column_header_cell("Line Items"),
                                        rx.table.column_header_cell("Amount"),
                                        rx.table.column_header_cell("Status"),
                                        rx.table.column_header_cell("Actions"),
                                    ),
                                    style={"background": "#F8F7F4"},
                                ),
                                rx.table.body(
                                    rx.foreach(
                                        InventoryState.paginated_trashed_orders,
                                        _render_trashed_order_row,
                                    )
                                ),
                                width="100%",
                                min_width="780px",
                            ),
                            width="100%",
                            overflow_x="auto",
                        ),
                        pagination_bar(
                            InventoryState.trash_page,
                            InventoryState.trash_total_pages,
                            InventoryState.prev_trash_page,
                            InventoryState.next_trash_page,
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    rx.center(
                        rx.vstack(
                            rx.center(
                                rx.icon("trash-2", size=28, color="#EA4C89"),
                                width="52px",
                                height="52px",
                                border_radius="999px",
                                background="#FDF2F8",
                            ),
                            rx.text("No trashed Purchase Orders", weight="bold", color="#0D0C22"),
                            rx.text(
                                "Purchase Orders moved to Trash will appear here.",
                                size="2",
                                color="#6E6D7A",
                                text_align="center",
                            ),
                            spacing="2",
                            align="center",
                            padding="48px",
                        ),
                        width="100%",
                    ),
                ),
            ),
        ),
        border_radius="18px",
        background="#FFFFFF",
        border="1px solid #E7E7E9",
        box_shadow="0 4px 24px rgba(13, 12, 34, 0.04)",
        overflow="hidden",
        width="100%",
    )


def _admin_dashboard_shell() -> rx.Component:
    return rx.flex(
        mobile_top_navbar("admin"),
        mobile_nav_drawer("admin"),
        reflexstock_top_header("admin"),
        inventory_item_modal(),
        stock_adjustment_modal(),
        delete_confirmation_modal(),
        delete_order_confirmation_modal(),
        empty_trash_confirmation_modal(),
        admin_order_detail_modal(),
        admin_pin_settings_modal(),
        rx.box(
            rx.vstack(
                rx.hstack(
                    rx.vstack(
                        rx.text(
                            rx.match(
                                InventoryState.admin_active_tab,
                                ("inventory", "LIVE WAREHOUSE INVENTORY"),
                                ("analytics", "REAL-TIME ANALYTICS & STREAMING STUDIO"),
                                ("ledger", "IMMUTABLE STOCK MOVEMENT AUDIT LOG"),
                                ("orders", "B2B PURCHASE ORDER QUEUE"),
                                ("carts", "LIVE BUYER DRAFT POS"),
                                ("archive", "DISCONTINUED & ARCHIVED SKUS"),
                                "RECOVERY BIN",
                            ),
                            font_size="10px",
                            weight="bold",
                            color="#EA4C89",
                            style={"fontFamily": "'IBM Plex Mono', monospace", "letterSpacing": "0.08em"},
                        ),
                        rx.heading(
                            rx.match(
                                InventoryState.admin_active_tab,
                                ("inventory", "Warehouse Inventory & Bin Control"),
                                ("analytics", "Live Charts, Telemetry & FX Studio"),
                                ("ledger", "Stock Movement & Adjustment Ledger"),
                                ("orders", "Purchase Orders & Fulfillment"),
                                ("carts", "Open Buyer Draft POs"),
                                ("archive", "Archived Wholesale SKUs"),
                                "Deleted SKUs & Purchase Orders",
                            ),
                            size=rx.breakpoints(initial="6", md="7"),
                            weight="bold",
                            color="#0D0C22",
                            style={"fontFamily": "'Source Serif 4', Georgia, serif", "letterSpacing": "-0.02em"},
                        ),
                        spacing="0",
                        align="start",
                    ),
                    rx.spacer(),
                    rx.hstack(
                        rx.cond(
                            InventoryState.admin_active_tab != "analytics",
                            rx.button(
                                rx.icon("bar-chart-3", size=14),
                                "Live Charts",
                                size="2",
                                radius="full",
                                variant="soft",
                                color_scheme="crimson",
                                on_click=AnalyticsState.open_analytics_tab,
                                cursor="pointer",
                            ),
                            rx.fragment(),
                        ),
                        rx.cond(
                            InventoryState.admin_active_tab != "ledger",
                            rx.button(
                                rx.icon("history", size=14),
                                f"Audit Log ({InventoryState.total_movements_count})",
                                size="2",
                                radius="full",
                                variant="outline",
                                color_scheme="gray",
                                style={"background": "#FFFFFF", "cursor": "pointer"},
                                on_click=InventoryState.jump_to_ledger,
                            ),
                            rx.fragment(),
                        ),
                        rx.cond(
                            InventoryState.admin_active_tab == "trash",
                            rx.button(
                                rx.icon("arrow-left", size=14),
                                "Back to Inventory",
                                size="2",
                                radius="full",
                                variant="outline",
                                color_scheme="gray",
                                style={"background": "#FFFFFF", "cursor": "pointer"},
                                on_click=InventoryState.set_admin_active_tab("inventory"),
                            ),
                            rx.fragment(),
                        ),
                        spacing="2",
                        align="center",
                    ),
                    width="100%",
                    align="end",
                    wrap="wrap",
                    spacing="2",
                ),
                rx.cond(
                    InventoryState.show_initial_skeleton,
                    kpi_grid_skeleton(),
                    rx.grid(
                        _dribbble_kpi_card(
                            "ACTIVE SKUS",
                            f"{InventoryState.active_sku_count} SKUs",
                            f"{InventoryState.total_units_in_stock} units on hand • {InventoryState.archived_sku_count} archived",
                            "boxes",
                            "#EA4C89",
                            "#FDF2F8",
                            InventoryState.jump_to_inventory_all,
                        ),
                        _dribbble_kpi_card(
                            "WAREHOUSE VALUE",
                            InventoryState.total_inventory_value_fmt,
                            f"{InventoryState.active_carts_count} open PO drafts ({InventoryState.active_carts_total_value_fmt})",
                            "philippine-peso",
                            "#D97706",
                            "#FEF3C7",
                            InventoryState.jump_to_active_carts,
                        ),
                        _dribbble_kpi_card(
                            "REORDER ALERTS",
                            f"{InventoryState.low_stock_count} Low / Out",
                            f"{InventoryState.over_stock_count} Over-Stock • {InventoryState.total_movements_count} ledger entries",
                            "triangle-alert",
                            "#E11D48",
                            "#FFE4E6",
                            InventoryState.jump_to_low_stock,
                        ),
                        _dribbble_kpi_card(
                            "PO REVENUE",
                            InventoryState.completed_revenue_fmt,
                            f"{InventoryState.pending_revenue_fmt} pending ({InventoryState.pending_orders_count} open POs)",
                            "file-text",
                            "#059669",
                            "#ECFDF5",
                            InventoryState.jump_to_pending_orders,
                        ),
                        columns=rx.breakpoints(initial="1", sm="2", lg="4"),
                        spacing="4",
                        width="100%",
                    ),
                ),
                rx.match(
                    InventoryState.admin_active_tab,
                    ("inventory", _inventory_management_section()),
                    ("analytics", analytics_dashboard_section()),
                    ("ledger", _stock_ledger_section()),
                    ("archive", _archived_inventory_section()),
                    ("carts", _active_carts_section()),
                    ("trash", _trash_bin_section()),
                    _orders_management_section(),
                ),
                spacing="5",
                width="100%",
                max_width="1520px",
                margin_x="auto",
            ),
            flex="1",
            min_width="0",
            min_height="0",
            width="100%",
            overflow_y="auto",
            overflow_x="hidden",
            padding=rx.breakpoints(initial="16px", sm="24px", lg="28px 32px"),
            background="#F8F7F4",
        ),
        direction="column",
        width="100%",
        max_width="100vw",
        height="100dvh",
        overflow="hidden",
        background="#F8F7F4",
    )


def admin_dashboard_page() -> rx.Component:
    return admin_route_guard(_admin_dashboard_shell())
