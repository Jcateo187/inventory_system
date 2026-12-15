"""ReflexStock Dribbble-Style Top Navigation Bar (Italic Serif Wordmark, Pill Search w/ Rose Action, Mobile Drawer & Pagination)."""

import reflex as rx

from inventory_system.state.analytics_state import AnalyticsState
from inventory_system.state.auth_state import AuthState
from inventory_system.state.cart_state import CartState
from inventory_system.state.inventory_state import InventoryState


def reflexstock_brand_logo(
    size: str = "6",
    show_store_badge: bool = True,
    inverted: bool = False,
) -> rx.Component:
    """Dribbble-inspired expressive italic serif wordmark with signature rose dot."""
    text_color = "#FFFFFF" if inverted else "#0D0C22"
    badge_bg = "rgba(255, 255, 255, 0.16)" if inverted else "#FDF2F8"
    badge_color = "#FFFFFF" if inverted else "#EA4C89"
    badge_label = "PRO" if show_store_badge else "OPS"

    return rx.hstack(
        rx.hstack(
            rx.text(
                "ReflexStock",
                size=size,
                weight="bold",
                color=text_color,
                style={
                    "fontFamily": "'Source Serif 4', Georgia, serif",
                    "fontStyle": "italic",
                    "letterSpacing": "-0.03em",
                    "lineHeight": "1",
                },
            ),
            rx.box(
                width="7px",
                height="7px",
                border_radius="999px",
                background="#EA4C89",
                margin_top="8px",
                flex_shrink="0",
            ),
            spacing="1",
            align="center",
        ),
        rx.box(
            rx.text(
                badge_label,
                font_size="10px",
                weight="bold",
                color=badge_color,
                letter_spacing="0.06em",
            ),
            padding_x="7px",
            padding_y="2px",
            border_radius="999px",
            background=badge_bg,
            flex_shrink="0",
        ),
        spacing="2",
        align="center",
        flex_shrink="0",
    )


def _dribbble_nav_pill(
    label: str,
    is_active: rx.Var[bool] | bool,
    on_click_handler,
    badge_val: rx.Var[int] | None = None,
    badge_loading: rx.Var[bool] | bool = False,
    danger: bool = False,
) -> rx.Component:
    active_badge_bg = "#EA4C89" if danger else "#0D0C22"
    return rx.box(
        rx.hstack(
            rx.text(
                label,
                size="2",
                weight=rx.cond(is_active, "bold", "medium"),
                color=rx.cond(is_active, "#0D0C22", "#6E6D7A"),
                white_space="nowrap",
            ),
            rx.cond(
                badge_val is not None,
                rx.skeleton(
                    rx.box(
                        rx.text(
                            badge_val,
                            font_size="10px",
                            weight="bold",
                            color=rx.cond(is_active, "#FFFFFF", "#3D3D4E"),
                        ),
                        padding_x="7px",
                        padding_y="1px",
                        border_radius="999px",
                        background=rx.cond(is_active, active_badge_bg, "#F3F3F6"),
                    ),
                    loading=badge_loading,
                ),
                rx.fragment(),
            ),
            spacing="2",
            align="center",
        ),
        padding_x="14px",
        padding_y="8px",
        border_radius="999px",
        background=rx.cond(is_active, "#F8F7F4", "transparent"),
        cursor="pointer",
        _hover={"background": "#F8F7F4"},
        transition="background 0.15s ease",
        on_click=on_click_handler,
        flex_shrink="0",
    )


def _dribbble_pill_search() -> rx.Component:
    """Signature Dribbble rounded pill search input with 250ms WebSocket debouncing."""
    return rx.hstack(
        rx.debounce_input(
            rx.el.input(
                placeholder="What supplies are you sourcing?",
                value=InventoryState.search_query,
                on_change=InventoryState.set_search_query,
                style={
                    "width": "100%",
                    "border": "none",
                    "outline": "none",
                    "background": "transparent",
                    "fontSize": "14px",
                    "color": "#0D0C22",
                    "paddingLeft": "14px",
                    "paddingRight": "8px",
                },
            ),
            debounce_timeout=250,
            force_notify_by_enter=True,
            force_notify_on_blur=True,
        ),
        rx.cond(
            InventoryState.search_query != "",
            rx.icon_button(
                rx.icon("x", size=14),
                size="1",
                radius="full",
                variant="ghost",
                color_scheme="gray",
                title="Clear search",
                on_click=InventoryState.clear_search_query,
                cursor="pointer",
            ),
            rx.fragment(),
        ),
        rx.center(
            rx.icon("search", size=15, color="#FFFFFF"),
            width="34px",
            height="34px",
            border_radius="999px",
            background="#EA4C89",
            flex_shrink="0",
            cursor="pointer",
            _hover={"background": "#F082AC"},
            transition="background 0.15s ease",
        ),
        align="center",
        spacing="1",
        width="100%",
        height="44px",
        padding_right="5px",
        padding_left="4px",
        border_radius="999px",
        background="#F3F3F6",
        border="1.5px solid transparent",
        _hover={"background": "#FFFFFF", "border_color": "rgba(234, 76, 137, 0.35)"},
        transition="all 0.15s ease",
    )


def _shop_top_header() -> rx.Component:
    return rx.box(
        rx.hstack(
            reflexstock_brand_logo(size="6", show_store_badge=True, inverted=False),
            rx.box(
                rx.cond(
                    CartState.shop_active_tab == "catalog",
                    _dribbble_pill_search(),
                    rx.fragment(),
                ),
                flex="1",
                max_width="400px",
                min_width="220px",
                padding_left="12px",
            ),
            rx.hstack(
                _dribbble_nav_pill(
                    "Explore",
                    CartState.shop_active_tab == "catalog",
                    CartState.set_shop_active_tab("catalog"),
                    None,
                ),
                _dribbble_nav_pill(
                    "Purchase Orders",
                    CartState.shop_active_tab == "orders",
                    [CartState.set_shop_active_tab("orders"), CartState.load_user_orders],
                    CartState.user_orders.length(),
                    CartState.show_orders_skeleton,
                ),
                spacing="1",
                align="center",
                flex_shrink="0",
            ),
            rx.spacer(),
            rx.hstack(
                rx.box(
                    rx.hstack(
                        rx.icon("map-pin", size=14, color="#EA4C89"),
                        rx.text(
                            rx.cond(
                                AuthState.current_delivery_location != "",
                                AuthState.current_delivery_location,
                                "Set Address",
                            ),
                            size="2",
                            weight="medium",
                            color="#3D3D4E",
                            max_width="135px",
                            truncate=True,
                        ),
                        spacing="1",
                        align="center",
                    ),
                    padding_x="12px",
                    padding_y="7px",
                    border_radius="999px",
                    background="#F8F7F4",
                    border="1px solid #E7E7E9",
                    cursor="pointer",
                    _hover={"border_color": "#0D0C22"},
                    on_click=AuthState.open_onboarding_modal,
                    title="Update Shipping Address & Settlement Terms",
                ),
                rx.button(
                    rx.icon("shopping-bag", size=15),
                    rx.text("PO Draft", size="2", weight="bold"),
                    rx.skeleton(
                        rx.box(
                            rx.text(
                                f"{CartState.cart_total_items} • {CartState.cart_grand_total_fmt}",
                                font_size="11px",
                                weight="bold",
                                color="#FFFFFF",
                            ),
                            padding_x="8px",
                            padding_y="2px",
                            border_radius="999px",
                            background="#EA4C89",
                        ),
                        loading=CartState.show_cart_skeleton,
                    ),
                    size="2",
                    radius="full",
                    on_click=CartState.toggle_mobile_cart,
                    style={
                        "background": "#0D0C22",
                        "color": "#FFFFFF",
                        "paddingLeft": "16px",
                        "paddingRight": "10px",
                        "height": "40px",
                        "cursor": "pointer",
                        "flexShrink": "0",
                    },
                ),
                rx.hstack(
                    rx.center(
                        rx.text(AuthState.user_initial, weight="bold", size="2", color="#FFFFFF"),
                        width="36px",
                        height="36px",
                        border_radius="999px",
                        background="linear-gradient(135deg, #EA4C89 0%, #9333EA 100%)",
                        flex_shrink="0",
                        title=AuthState.current_full_name,
                    ),
                    rx.icon_button(
                        rx.icon("log-out", size=15),
                        size="2",
                        radius="full",
                        variant="ghost",
                        color_scheme="gray",
                        title="Sign Out",
                        loading=AuthState.is_logging_out,
                        on_click=AuthState.handle_logout,
                        cursor="pointer",
                    ),
                    spacing="1",
                    align="center",
                    flex_shrink="0",
                ),
                spacing="2",
                align="center",
                flex_shrink="0",
            ),
            width="100%",
            max_width="1480px",
            margin_x="auto",
            align="center",
            spacing="3",
        ),
        display=rx.breakpoints(initial="none", lg="flex"),
        align_items="center",
        width="100%",
        padding_x="32px",
        padding_y="14px",
        background="#FFFFFF",
        border_bottom="1px solid #F3F3F6",
        flex_shrink="0",
        z_index="50",
    )


def _admin_top_header() -> rx.Component:
    return rx.box(
        rx.hstack(
            reflexstock_brand_logo(size="5", show_store_badge=False, inverted=False),
            rx.hstack(
                _dribbble_nav_pill(
                    "Inventory",
                    InventoryState.admin_active_tab == "inventory",
                    InventoryState.set_admin_active_tab("inventory"),
                    InventoryState.active_sku_count,
                    InventoryState.show_initial_skeleton,
                ),
                _dribbble_nav_pill(
                    "Analytics",
                    InventoryState.admin_active_tab == "analytics",
                    AnalyticsState.open_analytics_tab,
                    None,
                ),
                _dribbble_nav_pill(
                    "Stock Ledger",
                    InventoryState.admin_active_tab == "ledger",
                    InventoryState.set_admin_active_tab("ledger"),
                    InventoryState.total_movements_count,
                    InventoryState.show_initial_skeleton,
                ),
                _dribbble_nav_pill(
                    "Purchase Orders",
                    InventoryState.admin_active_tab == "orders",
                    InventoryState.set_admin_active_tab("orders"),
                    InventoryState.total_orders_count,
                    InventoryState.show_initial_skeleton,
                ),
                _dribbble_nav_pill(
                    "Draft POs",
                    InventoryState.admin_active_tab == "carts",
                    InventoryState.set_admin_active_tab("carts"),
                    InventoryState.active_carts_count,
                    InventoryState.show_initial_skeleton,
                ),
                _dribbble_nav_pill(
                    "Archive",
                    InventoryState.admin_active_tab == "archive",
                    InventoryState.set_admin_active_tab("archive"),
                    InventoryState.archived_sku_count,
                    InventoryState.show_initial_skeleton,
                ),
                _dribbble_nav_pill(
                    "Trash",
                    InventoryState.admin_active_tab == "trash",
                    InventoryState.open_trash_view,
                    InventoryState.total_trash_count,
                    InventoryState.show_initial_skeleton,
                    danger=True,
                ),
                spacing="1",
                align="center",
                overflow_x="auto",
                padding_left="8px",
            ),
            rx.spacer(),
            rx.hstack(
                rx.button(
                    rx.icon("plus", size=14),
                    "Add SKU",
                    size="2",
                    radius="full",
                    on_click=InventoryState.open_create_modal,
                    style={
                        "background": "#EA4C89",
                        "color": "#FFFFFF",
                        "fontWeight": "bold",
                        "paddingLeft": "16px",
                        "paddingRight": "16px",
                        "height": "38px",
                        "cursor": "pointer",
                        "flexShrink": "0",
                    },
                ),
                rx.icon_button(
                    rx.icon("key-round", size=15, color="#3D3D4E"),
                    size="2",
                    radius="full",
                    variant="soft",
                    color_scheme="gray",
                    title="Admin Sign-Up PIN",
                    on_click=InventoryState.open_admin_pin_modal,
                    cursor="pointer",
                ),
                rx.center(
                    rx.text(AuthState.user_initial, weight="bold", size="2", color="#FFFFFF"),
                    width="34px",
                    height="34px",
                    border_radius="999px",
                    background="#0D0C22",
                    flex_shrink="0",
                    title=AuthState.current_full_name,
                ),
                rx.button(
                    rx.icon("log-out", size=13),
                    "Sign Out",
                    size="2",
                    radius="full",
                    variant="outline",
                    color_scheme="gray",
                    loading=AuthState.is_logging_out,
                    on_click=AuthState.handle_logout,
                    cursor="pointer",
                ),
                spacing="2",
                align="center",
                flex_shrink="0",
            ),
            width="100%",
            max_width="1520px",
            margin_x="auto",
            align="center",
            spacing="2",
        ),
        display=rx.breakpoints(initial="none", lg="flex"),
        align_items="center",
        width="100%",
        padding_x="28px",
        padding_y="14px",
        background="#FFFFFF",
        border_bottom="1px solid #F3F3F6",
        flex_shrink="0",
        z_index="50",
    )


def reflexstock_top_header(context: str = "shop") -> rx.Component:
    if context == "admin":
        return _admin_top_header()
    return _shop_top_header()


def _drawer_nav_button(
    icon_name: str,
    label: str,
    is_active: rx.Var[bool] | bool,
    on_click_handler,
    badge_val: rx.Var[int] | None = None,
    badge_loading: rx.Var[bool] | bool = False,
) -> rx.Component:
    return rx.box(
        rx.hstack(
            rx.icon(
                icon_name,
                size=17,
                color=rx.cond(is_active, "#EA4C89", "#6E6D7A"),
            ),
            rx.text(
                label,
                size="2",
                weight=rx.cond(is_active, "bold", "medium"),
                color=rx.cond(is_active, "#0D0C22", "#3D3D4E"),
            ),
            rx.spacer(),
            rx.cond(
                badge_val is not None,
                rx.skeleton(
                    rx.box(
                        rx.text(
                            badge_val,
                            size="1",
                            weight="bold",
                            color=rx.cond(is_active, "#FFFFFF", "#3D3D4E"),
                        ),
                        padding_x="8px",
                        padding_y="1px",
                        border_radius="999px",
                        background=rx.cond(is_active, "#EA4C89", "#F3F3F6"),
                    ),
                    loading=badge_loading,
                ),
                rx.fragment(),
            ),
            width="100%",
            align="center",
            spacing="3",
        ),
        padding_x="14px",
        padding_y="10px",
        border_radius="12px",
        background=rx.cond(is_active, "#FDF2F8", "transparent"),
        cursor="pointer",
        _hover={"background": "#F8F7F4"},
        on_click=on_click_handler,
        width="100%",
    )


def mobile_top_navbar(context: str = "shop") -> rx.Component:
    is_admin_ctx = context == "admin"
    return rx.box(
        rx.hstack(
            rx.icon_button(
                rx.icon("menu", size=20, color="#0D0C22"),
                size="2",
                radius="full",
                variant="ghost",
                color_scheme="gray",
                on_click=InventoryState.toggle_mobile_nav,
                cursor="pointer",
            ),
            reflexstock_brand_logo(size="5", show_store_badge=not is_admin_ctx, inverted=False),
            rx.spacer(),
            rx.cond(
                is_admin_ctx,
                rx.hstack(
                    rx.icon_button(
                        rx.icon("sliders-horizontal", size=15),
                        size="2",
                        radius="full",
                        variant="soft",
                        color_scheme="gray",
                        title="Adjust Stock",
                        on_click=InventoryState.open_adjust_modal_general,
                        cursor="pointer",
                    ),
                    rx.button(
                        rx.icon("plus", size=15),
                        "SKU",
                        size="2",
                        radius="full",
                        style={
                            "background": "#EA4C89",
                            "color": "white",
                            "fontWeight": "bold",
                            "cursor": "pointer",
                        },
                        on_click=InventoryState.open_create_modal,
                    ),
                    spacing="2",
                    align="center",
                ),
                rx.button(
                    rx.icon("shopping-bag", size=15),
                    rx.text("PO", size="2", weight="bold"),
                    rx.skeleton(
                        rx.box(
                            rx.text(
                                CartState.cart_total_items,
                                size="1",
                                weight="bold",
                                color="#FFFFFF",
                            ),
                            padding_x="7px",
                            padding_y="1px",
                            border_radius="999px",
                            background="#EA4C89",
                        ),
                        loading=CartState.show_cart_skeleton,
                    ),
                    size="2",
                    radius="full",
                    on_click=CartState.toggle_mobile_cart,
                    style={
                        "background": "#0D0C22",
                        "color": "#FFFFFF",
                        "cursor": "pointer",
                    },
                ),
            ),
            width="100%",
            align="center",
            spacing="2",
        ),
        display=rx.breakpoints(initial="flex", lg="none"),
        align_items="center",
        width="100%",
        padding_x="16px",
        padding_y="12px",
        background="#FFFFFF",
        border_bottom="1px solid #F3F3F6",
        flex_shrink="0",
        z_index="45",
    )


def mobile_nav_drawer(context: str = "shop") -> rx.Component:
    is_admin_ctx = context == "admin"
    return rx.cond(
        InventoryState.mobile_nav_open,
        rx.box(
            rx.box(
                position="fixed",
                inset="0",
                background="rgba(13, 12, 34, 0.42)",
                backdrop_filter="blur(4px)",
                z_index="70",
                on_click=InventoryState.close_mobile_nav,
            ),
            rx.box(
                rx.vstack(
                    rx.hstack(
                        reflexstock_brand_logo(size="5", show_store_badge=not is_admin_ctx),
                        rx.spacer(),
                        rx.icon_button(
                            rx.icon("x", size=18),
                            size="2",
                            radius="full",
                            variant="ghost",
                            color_scheme="gray",
                            on_click=InventoryState.close_mobile_nav,
                            cursor="pointer",
                        ),
                        width="100%",
                        align="center",
                        padding_bottom="8px",
                    ),
                    rx.divider(border_color="#F3F3F6"),
                    rx.cond(
                        is_admin_ctx,
                        rx.vstack(
                            _drawer_nav_button(
                                "package",
                                "Inventory",
                                InventoryState.admin_active_tab == "inventory",
                                [InventoryState.set_admin_active_tab("inventory"), InventoryState.close_mobile_nav],
                                InventoryState.active_sku_count,
                                InventoryState.show_initial_skeleton,
                            ),
                            _drawer_nav_button(
                                "bar-chart-3",
                                "Analytics & Live Stream",
                                InventoryState.admin_active_tab == "analytics",
                                [AnalyticsState.open_analytics_tab, InventoryState.close_mobile_nav],
                                None,
                            ),
                            _drawer_nav_button(
                                "history",
                                "Stock Ledger",
                                InventoryState.admin_active_tab == "ledger",
                                [InventoryState.set_admin_active_tab("ledger"), InventoryState.close_mobile_nav],
                                InventoryState.total_movements_count,
                                InventoryState.show_initial_skeleton,
                            ),
                            _drawer_nav_button(
                                "file-text",
                                "Purchase Orders",
                                InventoryState.admin_active_tab == "orders",
                                [InventoryState.set_admin_active_tab("orders"), InventoryState.close_mobile_nav],
                                InventoryState.total_orders_count,
                                InventoryState.show_initial_skeleton,
                            ),
                            _drawer_nav_button(
                                "clipboard-list",
                                "Draft POs",
                                InventoryState.admin_active_tab == "carts",
                                [InventoryState.set_admin_active_tab("carts"), InventoryState.close_mobile_nav],
                                InventoryState.active_carts_count,
                                InventoryState.show_initial_skeleton,
                            ),
                            _drawer_nav_button(
                                "archive",
                                "Archive",
                                InventoryState.admin_active_tab == "archive",
                                [InventoryState.set_admin_active_tab("archive"), InventoryState.close_mobile_nav],
                                InventoryState.archived_sku_count,
                                InventoryState.show_initial_skeleton,
                            ),
                            _drawer_nav_button(
                                "trash-2",
                                "Trash",
                                InventoryState.admin_active_tab == "trash",
                                [InventoryState.open_trash_view, InventoryState.close_mobile_nav],
                                InventoryState.total_trash_count,
                                InventoryState.show_initial_skeleton,
                            ),
                            spacing="2",
                            width="100%",
                        ),
                        rx.vstack(
                            _drawer_nav_button(
                                "sparkles",
                                "Explore Supplies",
                                CartState.shop_active_tab == "catalog",
                                [CartState.set_shop_active_tab("catalog"), InventoryState.close_mobile_nav],
                                None,
                            ),
                            _drawer_nav_button(
                                "file-text",
                                "Purchase Orders",
                                CartState.shop_active_tab == "orders",
                                [
                                    CartState.set_shop_active_tab("orders"),
                                    CartState.load_user_orders,
                                    InventoryState.close_mobile_nav,
                                ],
                                CartState.user_orders.length(),
                                CartState.show_orders_skeleton,
                            ),
                            spacing="2",
                            width="100%",
                        ),
                    ),
                    rx.spacer(),
                    rx.box(
                        rx.vstack(
                            rx.hstack(
                                rx.center(
                                    rx.text(AuthState.user_initial, weight="bold", size="2", color="white"),
                                    width="36px",
                                    height="36px",
                                    border_radius="999px",
                                    background="linear-gradient(135deg, #EA4C89 0%, #9333EA 100%)",
                                    flex_shrink="0",
                                ),
                                rx.vstack(
                                    rx.text(
                                        AuthState.current_full_name,
                                        size="2",
                                        weight="bold",
                                        color="#0D0C22",
                                        max_width="150px",
                                        truncate=True,
                                    ),
                                    rx.text(
                                        f"@{AuthState.current_username}",
                                        size="1",
                                        color="#6E6D7A",
                                    ),
                                    spacing="0",
                                    align="start",
                                ),
                                spacing="2",
                                align="center",
                                width="100%",
                            ),
                            rx.cond(
                                ~is_admin_ctx,
                                rx.button(
                                    rx.icon("map-pin", size=14),
                                    rx.cond(
                                        AuthState.current_delivery_location != "",
                                        AuthState.current_delivery_location,
                                        "Shipping & Terms",
                                    ),
                                    width="100%",
                                    size="2",
                                    radius="full",
                                    variant="outline",
                                    color_scheme="gray",
                                    on_click=[InventoryState.close_mobile_nav, AuthState.open_onboarding_modal],
                                    cursor="pointer",
                                ),
                                rx.button(
                                    rx.icon("key-round", size=14),
                                    "Admin Sign-Up PIN",
                                    width="100%",
                                    size="2",
                                    radius="full",
                                    variant="outline",
                                    color_scheme="gray",
                                    on_click=[InventoryState.close_mobile_nav, InventoryState.open_admin_pin_modal],
                                    cursor="pointer",
                                ),
                            ),
                            rx.button(
                                rx.icon("log-out", size=14),
                                "Sign Out",
                                width="100%",
                                size="2",
                                radius="full",
                                style={
                                    "background": "#0D0C22",
                                    "color": "#FFFFFF",
                                    "fontWeight": "bold",
                                    "cursor": "pointer",
                                },
                                loading=AuthState.is_logging_out,
                                on_click=[InventoryState.close_mobile_nav, AuthState.handle_logout],
                            ),
                            spacing="2",
                            width="100%",
                        ),
                        padding="14px",
                        border_radius="16px",
                        background="#F8F7F4",
                        width="100%",
                    ),
                    width="100%",
                    height="100%",
                    spacing="3",
                ),
                position="fixed",
                top="0",
                left="0",
                width="min(285px, 85vw)",
                height="100dvh",
                padding="20px 16px",
                background="#FFFFFF",
                box_shadow="16px 0 40px rgba(13, 12, 34, 0.14)",
                z_index="75",
            ),
            display=rx.breakpoints(initial="block", lg="none"),
        ),
        rx.fragment(),
    )


def pagination_bar(
    current_page: rx.Var[int],
    total_pages: rx.Var[int],
    on_prev,
    on_next,
) -> rx.Component:
    return rx.hstack(
        rx.button(
            rx.icon("chevron-left", size=15),
            "Prev",
            size="2",
            radius="full",
            variant="outline",
            color_scheme="gray",
            disabled=current_page <= 1,
            on_click=on_prev,
            cursor="pointer",
        ),
        rx.box(
            rx.text(
                f"Page {current_page} of {total_pages}",
                size="2",
                weight="bold",
                color="#0D0C22",
            ),
            padding_x="16px",
            padding_y="6px",
            border_radius="999px",
            background="#F8F7F4",
        ),
        rx.button(
            "Next",
            rx.icon("chevron-right", size=15),
            size="2",
            radius="full",
            variant="outline",
            color_scheme="gray",
            disabled=current_page >= total_pages,
            on_click=on_next,
            cursor="pointer",
        ),
        justify="center",
        align="center",
        spacing="2",
        wrap="wrap",
        width="100%",
        padding_y="16px",
    )
