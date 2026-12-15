"""ReflexStock Dribbble-Style B2B Wholesale Catalog, Frameless Shot Cards, Quick-Order Table & PO Draft Drawer."""

import reflex as rx

from inventory_system.components.badges import (
    category_badge,
    order_status_badge,
    stock_status_badge,
)
from inventory_system.components.guards import authenticated_route_guard
from inventory_system.components.navbar import (
    mobile_nav_drawer,
    mobile_top_navbar,
    pagination_bar,
    reflexstock_top_header,
)
from inventory_system.components.skeletons import (
    cart_panel_skeleton,
    inventory_table_skeleton,
    orders_feed_skeleton,
    product_grid_skeleton,
)
from inventory_system.models import CartItem, InventoryItem, OrderRecord
from inventory_system.services.sqlite_client import B2B_PAYMENT_TERMS
from inventory_system.state.auth_state import AuthState
from inventory_system.state.cart_state import CartState
from inventory_system.state.inventory_state import CATEGORIES, InventoryState

PROCUREMENT_HELPER_SCRIPT = """
(function() {
    window.detectUserBrowserLocation = function() {
        return new Promise(function(resolve) {
            if (!navigator.geolocation) {
                resolve('ERR|Geolocation is not supported by your browser.');
                return;
            }
            var allowed = window.confirm('ReflexStock Wholesale would like permission to access your current GPS location to auto-fill your Receiving Address. Allow location access?');
            if (!allowed) {
                resolve('ERR|Location permission was cancelled by user.');
                return;
            }
            navigator.geolocation.getCurrentPosition(
                function(pos) {
                    var lat = pos.coords.latitude.toFixed(5);
                    var lon = pos.coords.longitude.toFixed(5);
                    fetch('https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=' + lat + '&lon=' + lon)
                        .then(function(r) { return r.json(); })
                        .then(function(data) {
                            if (data && data.display_name) {
                                resolve('OK|' + data.display_name);
                            } else {
                                resolve('OK|Verified GPS Address (' + lat + ', ' + lon + ')');
                            }
                        })
                        .catch(function() {
                            resolve('OK|Verified GPS Address (' + lat + ', ' + lon + ')');
                        });
                },
                function(err) {
                    if (err && err.code === 1) {
                        resolve('ERR|Browser location permission denied. Please allow location access in your browser settings.');
                    } else {
                        resolve('ERR|Unable to retrieve your current location. Please type your address manually.');
                    }
                },
                { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 }
            );
        });
    };

    if (!window._reflexstockEnterKeyBound) {
        window._reflexstockEnterKeyBound = true;
        document.addEventListener('keydown', function(e) {
            if (e.key !== 'Enter') return;
            var active = document.activeElement;
            if (active && active.id === 'reflexstock-onboarding-location-input' && !e.shiftKey) {
                e.preventDefault();
                var saveBtn = document.getElementById('reflexstock-onboarding-submit-btn');
                if (saveBtn && !saveBtn.disabled) saveBtn.click();
                return;
            }
            var addBtn = document.getElementById('reflexstock-modal-add-to-cart-btn');
            if (addBtn && !addBtn.disabled) {
                var tag = active ? active.tagName.toUpperCase() : '';
                if (tag !== 'INPUT' && tag !== 'TEXTAREA' && tag !== 'BUTTON' && tag !== 'A') {
                    e.preventDefault();
                    addBtn.click();
                }
            }
        });
    }
})();
"""

SHOP_SORT_OPTIONS: list[str] = [
    "SKU (A–Z)",
    "Newest",
    "Oldest",
    "Price: Low to High",
    "Price: High to Low",
    "Stock: High to Low",
]

USER_ORDER_STATUS_FILTERS: list[str] = [
    "All",
    "Pending",
    "Processing",
    "Completed",
    "Cancelled",
]

USER_ORDER_SORT_OPTIONS: list[str] = [
    "Newest",
    "Oldest",
    "Highest Total",
    "Lowest Total",
]

_DRIBBBLE_DIALOG_STYLE = {
    "background": "#FFFFFF",
    "border": "1px solid #E7E7E9",
    "borderRadius": "20px",
    "boxShadow": "0 24px 64px rgba(13, 12, 34, 0.16)",
}


def _category_pill(cat: str) -> rx.Component:
    """Dribbble-style minimalist pill category tab."""
    selected = InventoryState.selected_category == cat
    return rx.box(
        rx.hstack(
            rx.cond(
                selected,
                rx.box(
                    width="6px",
                    height="6px",
                    border_radius="999px",
                    background="#EA4C89",
                    flex_shrink="0",
                ),
                rx.fragment(),
            ),
            rx.text(
                cat,
                size="2",
                weight=rx.cond(selected, "bold", "medium"),
                color=rx.cond(selected, "#0D0C22", "#6E6D7A"),
                white_space="nowrap",
            ),
            spacing="2",
            align="center",
        ),
        padding_x="16px",
        padding_y="8px",
        border_radius="999px",
        background=rx.cond(selected, "#F8F7F4", "transparent"),
        border=rx.cond(selected, "1px solid #E7E7E9", "1px solid transparent"),
        cursor="pointer",
        _hover={"background": "#F8F7F4", "color": "#0D0C22"},
        transition="all 0.15s ease",
        on_click=InventoryState.set_selected_category(cat),
        flex_shrink="0",
    )


def _user_onboarding_modal() -> rx.Component:
    return rx.dialog.root(
        rx.dialog.content(
            rx.form(
                rx.vstack(
                    rx.hstack(
                        rx.center(
                            rx.icon("building-2", size=20, color="#EA4C89"),
                            width="44px",
                            height="44px",
                            border_radius="14px",
                            background="#FDF2F8",
                            flex_shrink="0",
                        ),
                        rx.vstack(
                            rx.dialog.title(
                                "Shipping & Settlement Profile",
                                margin="0",
                                size="5",
                                color="#0D0C22",
                                style={"fontFamily": "'Source Serif 4', Georgia, serif"},
                            ),
                            rx.text(
                                "Set your receiving dock/office address and default Purchase Order billing terms",
                                size="1",
                                color="#6E6D7A",
                            ),
                            spacing="0",
                            align="start",
                        ),
                        spacing="3",
                        align="center",
                        width="100%",
                    ),
                    rx.divider(border_color="#F3F3F6"),
                    rx.cond(
                        AuthState.onboarding_error != "",
                        rx.callout(
                            AuthState.onboarding_error,
                            icon="triangle-alert",
                            color_scheme="crimson",
                            size="1",
                            width="100%",
                        ),
                        rx.fragment(),
                    ),
                    rx.vstack(
                        rx.hstack(
                            rx.icon("map-pin", size=14, color="#EA4C89"),
                            rx.text(
                                "Receiving Warehouse / Office Address *",
                                size="2",
                                weight="bold",
                                color="#0D0C22",
                            ),
                            rx.spacer(),
                            rx.button(
                                rx.icon("locate-fixed", size=13),
                                "Use GPS",
                                type="button",
                                size="1",
                                radius="full",
                                variant="soft",
                                color_scheme="gray",
                                loading=AuthState.is_detecting_location,
                                on_click=AuthState.request_browser_location,
                                cursor="pointer",
                            ),
                            spacing="2",
                            align="center",
                            width="100%",
                        ),
                        rx.text_area(
                            id="reflexstock-onboarding-location-input",
                            name="onboarding_location_input",
                            placeholder="Company Name, Floor/Dock, Street, City...",
                            value=AuthState.onboarding_location_input,
                            on_change=AuthState.set_onboarding_location_input,
                            rows="3",
                            width="100%",
                            style={"background": "#F8F7F4", "borderRadius": "12px"},
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    rx.vstack(
                        rx.hstack(
                            rx.icon("file-text", size=14, color="#EA4C89"),
                            rx.text(
                                "Default PO Settlement Terms *",
                                size="2",
                                weight="bold",
                                color="#0D0C22",
                            ),
                            spacing="2",
                            align="center",
                            width="100%",
                        ),
                        rx.select(
                            B2B_PAYMENT_TERMS,
                            value=AuthState.onboarding_payment_method,
                            on_change=AuthState.set_onboarding_payment_method,
                            size="2",
                            width="100%",
                        ),
                        rx.text(
                            "Net-30 corporate invoicing, bank transfer, or cash on delivery can also be adjusted per PO.",
                            size="1",
                            color="#6E6D7A",
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    rx.hstack(
                        rx.cond(
                            AuthState.current_delivery_location != "",
                            rx.dialog.close(
                                rx.button(
                                    "Cancel",
                                    type="button",
                                    radius="full",
                                    variant="outline",
                                    color_scheme="gray",
                                    cursor="pointer",
                                ),
                            ),
                            rx.fragment(),
                        ),
                        rx.button(
                            rx.icon("check", size=15),
                            "Save Procurement Profile",
                            id="reflexstock-onboarding-submit-btn",
                            type="submit",
                            flex="1",
                            size="3",
                            radius="full",
                            loading=AuthState.is_saving_onboarding,
                            style={
                                "background": "#0D0C22",
                                "color": "#FFFFFF",
                                "fontWeight": "bold",
                                "cursor": "pointer",
                            },
                        ),
                        spacing="3",
                        width="100%",
                        padding_top="4px",
                    ),
                    spacing="4",
                    width="100%",
                ),
                on_submit=AuthState.save_onboarding_profile,
                width="100%",
            ),
            max_width="470px",
            width="94vw",
            max_height="90dvh",
            overflow_y="auto",
            style=_DRIBBBLE_DIALOG_STYLE,
        ),
        open=AuthState.show_onboarding_modal,
        on_open_change=AuthState.set_show_onboarding_modal,
    )


def _product_detail_modal() -> rx.Component:
    """Dribbble Shot Lightbox — SKU Specification & Bulk Quantity Selector."""
    p = CartState.selected_product
    out_of_stock = p["stock"] <= 0
    return rx.dialog.root(
        rx.dialog.content(
            rx.vstack(
                rx.box(
                    rx.image(
                        src=p["image_url"],
                        width="100%",
                        height="250px",
                        object_fit="cover",
                        border_radius="14px",
                    ),
                    rx.hstack(
                        rx.box(
                            rx.text(
                                f"BIN {p['warehouse_bin']}",
                                font_size="10px",
                                weight="bold",
                                color="#FFFFFF",
                                style={"fontFamily": "'IBM Plex Mono', monospace"},
                            ),
                            padding_x="10px",
                            padding_y="4px",
                            border_radius="999px",
                            background="rgba(13, 12, 34, 0.85)",
                        ),
                        rx.box(
                            rx.text(
                                p["category"],
                                font_size="10px",
                                weight="bold",
                                color="#0D0C22",
                            ),
                            padding_x="10px",
                            padding_y="4px",
                            border_radius="999px",
                            background="rgba(255, 255, 255, 0.94)",
                        ),
                        position="absolute",
                        top="12px",
                        left="12px",
                        spacing="2",
                    ),
                    position="relative",
                    width="100%",
                    border_radius="14px",
                    overflow="hidden",
                    background="#F8F7F4",
                ),
                rx.vstack(
                    rx.hstack(
                        rx.dialog.title(
                            p["name"],
                            margin="0",
                            size="5",
                            color="#0D0C22",
                            style={"fontFamily": "'Source Serif 4', Georgia, serif"},
                        ),
                        rx.spacer(),
                        rx.box(
                            rx.text(
                                p["sku"],
                                font_size="11px",
                                weight="bold",
                                color="#EA4C89",
                                style={"fontFamily": "'IBM Plex Mono', monospace"},
                            ),
                            padding_x="10px",
                            padding_y="3px",
                            border_radius="999px",
                            background="#FDF2F8",
                        ),
                        width="100%",
                        align="center",
                        wrap="wrap",
                        spacing="2",
                    ),
                    rx.hstack(
                        rx.center(
                            rx.icon("factory", size=12, color="#EA4C89"),
                            width="24px",
                            height="24px",
                            border_radius="999px",
                            background="#FDF2F8",
                        ),
                        rx.text(p["supplier_name"], size="2", weight="medium", color="#3D3D4E"),
                        rx.text("•", size="2", color="#9E9EA7"),
                        rx.text(f"Unit: {p['unit_of_measure']}", size="2", color="#6E6D7A"),
                        spacing="2",
                        align="center",
                        wrap="wrap",
                    ),
                    rx.text(p["description"], size="2", color="#6E6D7A", line_height="1.6"),
                    rx.box(
                        rx.hstack(
                            rx.vstack(
                                rx.text(
                                    "WHOLESALE UNIT PRICE",
                                    font_size="10px",
                                    weight="bold",
                                    color="#6E6D7A",
                                    style={"fontFamily": "'IBM Plex Mono', monospace"},
                                ),
                                rx.text(
                                    f"{p['price_fmt']} / {p['unit_of_measure']}",
                                    size="5",
                                    weight="bold",
                                    color="#0D0C22",
                                    style={"fontFamily": "'IBM Plex Mono', monospace"},
                                ),
                                spacing="0",
                            ),
                            rx.spacer(),
                            rx.vstack(
                                rx.text(
                                    "WAREHOUSE STOCK",
                                    font_size="10px",
                                    weight="bold",
                                    color="#6E6D7A",
                                    style={"fontFamily": "'IBM Plex Mono', monospace"},
                                ),
                                rx.text(
                                    f"{p['stock']} available",
                                    size="2",
                                    weight="bold",
                                    color=rx.cond(out_of_stock, "#E11D48", "#059669"),
                                    style={"fontFamily": "'IBM Plex Mono', monospace"},
                                ),
                                spacing="0",
                                align="end",
                            ),
                            width="100%",
                            align="center",
                        ),
                        padding="12px 16px",
                        border_radius="14px",
                        background="#F8F7F4",
                        width="100%",
                    ),
                    rx.hstack(
                        rx.text("PO Quantity", size="2", weight="bold", color="#0D0C22"),
                        rx.hstack(
                            rx.button(
                                "5",
                                size="1",
                                radius="full",
                                variant="soft",
                                color_scheme="gray",
                                disabled=out_of_stock,
                                on_click=CartState.set_detail_bulk_qty(5),
                                cursor="pointer",
                            ),
                            rx.button(
                                "10",
                                size="1",
                                radius="full",
                                variant="soft",
                                color_scheme="gray",
                                disabled=out_of_stock,
                                on_click=CartState.set_detail_bulk_qty(10),
                                cursor="pointer",
                            ),
                            rx.button(
                                "20",
                                size="1",
                                radius="full",
                                variant="soft",
                                color_scheme="gray",
                                disabled=out_of_stock,
                                on_click=CartState.set_detail_bulk_qty(20),
                                cursor="pointer",
                            ),
                            spacing="1",
                        ),
                        rx.spacer(),
                        rx.hstack(
                            rx.icon_button(
                                rx.icon("minus", size=14),
                                size="2",
                                radius="full",
                                variant="outline",
                                color_scheme="gray",
                                on_click=CartState.decrement_detail_qty,
                                disabled=out_of_stock | (CartState.detail_quantity <= 1),
                                cursor="pointer",
                            ),
                            rx.text(
                                rx.cond(out_of_stock, 0, CartState.detail_quantity),
                                size="3",
                                weight="bold",
                                color="#0D0C22",
                                min_width="34px",
                                text_align="center",
                                style={"fontFamily": "'IBM Plex Mono', monospace"},
                            ),
                            rx.icon_button(
                                rx.icon("plus", size=14),
                                size="2",
                                radius="full",
                                variant="soft",
                                color_scheme="crimson",
                                on_click=CartState.increment_detail_qty,
                                disabled=out_of_stock | (CartState.detail_quantity >= p["stock"]),
                                cursor="pointer",
                            ),
                            spacing="2",
                            align="center",
                        ),
                        width="100%",
                        align="center",
                        wrap="wrap",
                        padding_y="4px",
                    ),
                    rx.hstack(
                        rx.dialog.close(
                            rx.button(
                                "Close",
                                radius="full",
                                variant="outline",
                                color_scheme="gray",
                                size="3",
                                cursor="pointer",
                            ),
                        ),
                        rx.button(
                            rx.icon(rx.cond(out_of_stock, "ban", "shopping-bag"), size=15),
                            rx.cond(
                                out_of_stock,
                                "Out of Stock",
                                f"Add to PO Draft ({CartState.detail_subtotal_fmt})",
                            ),
                            id="reflexstock-modal-add-to-cart-btn",
                            size="3",
                            radius="full",
                            flex="1",
                            disabled=out_of_stock,
                            style=rx.cond(
                                out_of_stock,
                                {
                                    "background": "#F3F3F6",
                                    "color": "#9E9EA7",
                                    "cursor": "not-allowed",
                                    "pointerEvents": "none",
                                },
                                {
                                    "background": "#EA4C89",
                                    "color": "#FFFFFF",
                                    "fontWeight": "bold",
                                    "cursor": "pointer",
                                },
                            ),
                            on_click=CartState.add_selected_product_to_cart,
                        ),
                        spacing="3",
                        width="100%",
                        padding_top="4px",
                    ),
                    spacing="3",
                    width="100%",
                ),
                spacing="4",
                width="100%",
            ),
            max_width="510px",
            width="94vw",
            max_height="90dvh",
            overflow_y="auto",
            style=_DRIBBBLE_DIALOG_STYLE,
        ),
        open=CartState.show_product_modal,
        on_open_change=CartState.set_show_product_modal,
    )


def _render_quick_order_table_row(item: InventoryItem) -> rx.Component:
    """Clean Dribbble-styled Quick-Order Table row with Bin/Supplier info and pill +1 / +5 controls."""
    out_of_stock = item["stock"] <= 0
    stock_changed = InventoryState.stock_changed_ids.contains(item["id"])
    price_changed = InventoryState.price_changed_ids.contains(item["id"])
    info_changed = InventoryState.info_changed_ids.contains(item["id"])

    return rx.table.row(
        rx.table.cell(
            rx.hstack(
                rx.image(
                    src=item["image_url"],
                    width="48px",
                    height="38px",
                    border_radius="10px",
                    object_fit="cover",
                    cursor="pointer",
                    on_click=CartState.open_product_detail(item),
                ),
                rx.vstack(
                    rx.text(
                        item["name"],
                        weight="bold",
                        size="2",
                        color=rx.cond(info_changed, "#EA4C89", "#0D0C22"),
                        cursor="pointer",
                        _hover={"color": "#EA4C89"},
                        on_click=CartState.open_product_detail(item),
                    ),
                    rx.text(
                        item["description"],
                        size="1",
                        color="#6E6D7A",
                        max_width="320px",
                        truncate=True,
                    ),
                    spacing="0",
                    align="start",
                ),
                spacing="3",
                align="center",
            )
        ),
        rx.table.cell(
            rx.vstack(
                rx.text(
                    item["sku"],
                    size="2",
                    weight="bold",
                    color="#0D0C22",
                    style={"fontFamily": "'IBM Plex Mono', monospace"},
                ),
                rx.hstack(
                    rx.box(
                        rx.text(
                            f"BIN {item['warehouse_bin']}",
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
                    ),
                    category_badge(item["category"]),
                    spacing="1",
                    align="center",
                ),
                spacing="1",
                align="start",
            )
        ),
        rx.table.cell(
            rx.text(item["supplier_name"], size="2", color="#3D3D4E"),
        ),
        rx.table.cell(
            rx.vstack(
                rx.box(
                    rx.text(
                        f"{item['stock']} {item['unit_of_measure']}s",
                        size="2",
                        weight="bold",
                        color=rx.cond(out_of_stock, "#E11D48", "#0D0C22"),
                        style={"fontFamily": "'IBM Plex Mono', monospace"},
                    ),
                    padding_x=rx.cond(stock_changed, "6px", "0px"),
                    border_radius="999px",
                    background=rx.cond(stock_changed, "#D1FAE5", "transparent"),
                    display="inline-block",
                ),
                stock_status_badge(item),
                spacing="1",
                align="start",
            )
        ),
        rx.table.cell(
            rx.vstack(
                rx.box(
                    rx.text(
                        item["price_fmt"],
                        size="3",
                        weight="bold",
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
            )
        ),
        rx.table.cell(
            rx.hstack(
                rx.button(
                    "+1",
                    size="1",
                    radius="full",
                    disabled=out_of_stock,
                    on_click=CartState.add_to_cart_qty(item, 1),
                    style=rx.cond(
                        out_of_stock,
                        {
                            "background": "#F3F3F6",
                            "color": "#9E9EA7",
                            "cursor": "not-allowed",
                        },
                        {
                            "background": "#0D0C22",
                            "color": "#FFFFFF",
                            "fontWeight": "bold",
                            "cursor": "pointer",
                        },
                    ),
                ),
                rx.button(
                    "+5",
                    size="1",
                    radius="full",
                    variant="soft",
                    color_scheme="crimson",
                    disabled=out_of_stock,
                    on_click=CartState.add_to_cart_qty(item, 5),
                    cursor="pointer",
                ),
                rx.icon_button(
                    rx.icon("eye", size=13),
                    size="1",
                    radius="full",
                    variant="ghost",
                    color_scheme="gray",
                    title="Inspect SKU & Bulk Quantity",
                    on_click=CartState.open_product_detail(item),
                    cursor="pointer",
                ),
                spacing="1",
                align="center",
            )
        ),
        align="center",
    )


def _wholesale_product_card(item: InventoryItem) -> rx.Component:
    """Iconic Dribbble Frameless Shot Card: Rounded 12px 4:3 media + crisp 2-row metadata directly beneath."""
    out_of_stock = item["stock"] <= 0
    stock_changed = InventoryState.stock_changed_ids.contains(item["id"])
    price_changed = InventoryState.price_changed_ids.contains(item["id"])
    info_changed = InventoryState.info_changed_ids.contains(item["id"])

    return rx.vstack(
        rx.box(
            rx.image(
                src=item["image_url"],
                width="100%",
                height="215px",
                object_fit="cover",
            ),
            rx.box(
                rx.text(
                    rx.cond(out_of_stock, "OUT OF STOCK", f"{item['stock']} IN STOCK"),
                    font_size="10px",
                    weight="bold",
                    color=rx.cond(out_of_stock, "#FFFFFF", "#0D0C22"),
                    style={"fontFamily": "'IBM Plex Mono', monospace"},
                ),
                position="absolute",
                top="10px",
                left="10px",
                padding_x="9px",
                padding_y="3px",
                border_radius="999px",
                background=rx.cond(
                    out_of_stock,
                    "#E11D48",
                    rx.cond(stock_changed, "#A7F3D0", "rgba(255, 255, 255, 0.92)"),
                ),
                box_shadow="0 2px 8px rgba(13, 12, 34, 0.12)",
            ),
            rx.box(
                rx.text(
                    f"BIN {item['warehouse_bin']}",
                    font_size="10px",
                    weight="bold",
                    color="#FFFFFF",
                    style={"fontFamily": "'IBM Plex Mono', monospace"},
                ),
                position="absolute",
                top="10px",
                right="10px",
                padding_x="9px",
                padding_y="3px",
                border_radius="999px",
                background="rgba(13, 12, 34, 0.80)",
            ),
            rx.box(
                rx.text(
                    item["category"],
                    font_size="10px",
                    weight="bold",
                    color="#FFFFFF",
                ),
                position="absolute",
                bottom="10px",
                left="10px",
                padding_x="9px",
                padding_y="3px",
                border_radius="999px",
                background="rgba(13, 12, 34, 0.68)",
                backdrop_filter="blur(6px)",
            ),
            position="relative",
            width="100%",
            height="215px",
            border_radius="12px",
            overflow="hidden",
            background="#F8F7F4",
            cursor="pointer",
            _hover={
                "box_shadow": "0 14px 32px rgba(13, 12, 34, 0.12)",
                "transform": "translateY(-2px)",
            },
            transition="all 0.2s ease",
            on_click=CartState.open_product_detail(item),
        ),
        rx.vstack(
            rx.hstack(
                rx.hstack(
                    rx.center(
                        rx.icon("package", size=12, color="#EA4C89"),
                        width="24px",
                        height="24px",
                        border_radius="999px",
                        background="#FDF2F8",
                        flex_shrink="0",
                    ),
                    rx.text(
                        item["name"],
                        size="2",
                        weight="bold",
                        color=rx.cond(info_changed, "#EA4C89", "#0D0C22"),
                        truncate=True,
                        min_width="0",
                        flex="1",
                    ),
                    spacing="2",
                    align="center",
                    flex="1",
                    min_width="0",
                    cursor="pointer",
                    on_click=CartState.open_product_detail(item),
                ),
                rx.box(
                    rx.text(
                        item["price_fmt"],
                        size="2",
                        weight="bold",
                        color="#0D0C22",
                        style={"fontFamily": "'IBM Plex Mono', monospace"},
                    ),
                    padding_x=rx.cond(price_changed, "6px", "0px"),
                    border_radius="999px",
                    background=rx.cond(price_changed, "#FEF3C7", "transparent"),
                    flex_shrink="0",
                ),
                width="100%",
                align="center",
                spacing="2",
            ),
            rx.hstack(
                rx.hstack(
                    rx.box(
                        rx.text(
                            item["sku"],
                            font_size="10px",
                            weight="bold",
                            color="#3D3D4E",
                            style={"fontFamily": "'IBM Plex Mono', monospace"},
                        ),
                        padding_x="6px",
                        padding_y="1px",
                        border_radius="6px",
                        background="#F3F3F6",
                        flex_shrink="0",
                    ),
                    rx.text(
                        item["supplier_name"],
                        size="1",
                        color="#6E6D7A",
                        truncate=True,
                        min_width="0",
                    ),
                    spacing="2",
                    align="center",
                    flex="1",
                    min_width="0",
                    cursor="pointer",
                    on_click=CartState.open_product_detail(item),
                ),
                rx.hstack(
                    rx.button(
                        "+1",
                        size="1",
                        radius="full",
                        disabled=out_of_stock,
                        style=rx.cond(
                            out_of_stock,
                            {
                                "background": "#F3F3F6",
                                "color": "#9E9EA7",
                                "cursor": "not-allowed",
                                "height": "24px",
                                "paddingLeft": "10px",
                                "paddingRight": "10px",
                            },
                            {
                                "background": "#0D0C22",
                                "color": "#FFFFFF",
                                "fontWeight": "bold",
                                "cursor": "pointer",
                                "height": "24px",
                                "paddingLeft": "10px",
                                "paddingRight": "10px",
                            },
                        ),
                        on_click=CartState.add_to_cart_qty(item, 1).stop_propagation,
                    ),
                    rx.button(
                        "+5",
                        size="1",
                        radius="full",
                        disabled=out_of_stock,
                        style=rx.cond(
                            out_of_stock,
                            {
                                "background": "#F3F3F6",
                                "color": "#9E9EA7",
                                "cursor": "not-allowed",
                                "height": "24px",
                                "paddingLeft": "10px",
                                "paddingRight": "10px",
                            },
                            {
                                "background": "#FDF2F8",
                                "color": "#EA4C89",
                                "fontWeight": "bold",
                                "cursor": "pointer",
                                "height": "24px",
                                "paddingLeft": "10px",
                                "paddingRight": "10px",
                            },
                        ),
                        on_click=CartState.add_to_cart_qty(item, 5).stop_propagation,
                    ),
                    spacing="1",
                    flex_shrink="0",
                ),
                width="100%",
                align="center",
                spacing="2",
            ),
            spacing="1",
            width="100%",
            padding_x="2px",
        ),
        spacing="2",
        width="100%",
    )


def _cart_line_item(c_item: CartItem) -> rx.Component:
    qty_changed = CartState.cart_qty_changed_ids.contains(c_item["item_id"])
    price_changed = CartState.cart_price_changed_ids.contains(
        c_item["item_id"]
    ) | InventoryState.price_changed_ids.contains(c_item["item_id"])
    return rx.box(
        rx.hstack(
            rx.image(
                src=c_item["image_url"],
                width="50px",
                height="50px",
                border_radius="10px",
                object_fit="cover",
            ),
            rx.vstack(
                rx.hstack(
                    rx.vstack(
                        rx.text(
                            c_item["name"],
                            weight="bold",
                            size="2",
                            color="#0D0C22",
                            truncate=True,
                            max_width="195px",
                        ),
                        rx.text(
                            f"{c_item['sku']} • BIN {c_item['warehouse_bin']}",
                            font_size="10px",
                            color="#6E6D7A",
                            style={"fontFamily": "'IBM Plex Mono', monospace"},
                        ),
                        spacing="0",
                        align="start",
                    ),
                    rx.spacer(),
                    rx.icon_button(
                        rx.icon("x", size=13),
                        size="1",
                        radius="full",
                        variant="ghost",
                        color_scheme="gray",
                        title="Remove line item",
                        on_click=CartState.remove_from_cart(c_item["item_id"]),
                        cursor="pointer",
                    ),
                    width="100%",
                    align="start",
                ),
                rx.hstack(
                    rx.box(
                        rx.text(
                            c_item["subtotal_fmt"],
                            weight="bold",
                            size="2",
                            color="#EA4C89",
                            style={"fontFamily": "'IBM Plex Mono', monospace"},
                        ),
                        padding_x=rx.cond(price_changed, "6px", "0px"),
                        border_radius="999px",
                        background=rx.cond(price_changed, "#FEF3C7", "transparent"),
                    ),
                    rx.spacer(),
                    rx.hstack(
                        rx.icon_button(
                            rx.icon("minus", size=11),
                            size="1",
                            radius="full",
                            variant="outline",
                            color_scheme="gray",
                            on_click=CartState.update_cart_quantity(c_item["item_id"], -1),
                            cursor="pointer",
                        ),
                        rx.box(
                            rx.text(
                                c_item["quantity"],
                                weight="bold",
                                size="2",
                                color=rx.cond(qty_changed, "#EA4C89", "#0D0C22"),
                                min_width="24px",
                                text_align="center",
                                style={"fontFamily": "'IBM Plex Mono', monospace"},
                            ),
                            padding_x="4px",
                            border_radius="999px",
                            background=rx.cond(qty_changed, "#FDF2F8", "transparent"),
                        ),
                        rx.icon_button(
                            rx.icon("plus", size=11),
                            size="1",
                            radius="full",
                            variant="soft",
                            color_scheme="crimson",
                            on_click=CartState.update_cart_quantity(c_item["item_id"], 1),
                            cursor="pointer",
                        ),
                        spacing="1",
                        align="center",
                    ),
                    width="100%",
                    align="center",
                ),
                spacing="1",
                width="100%",
            ),
            spacing="3",
            align="center",
            width="100%",
        ),
        padding="12px",
        border_radius="14px",
        background="#F8F7F4",
        width="100%",
    )


def _po_draft_panel_inner() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.hstack(
                rx.center(
                    rx.icon("shopping-bag", size=17, color="#EA4C89"),
                    width="38px",
                    height="38px",
                    border_radius="12px",
                    background="#FDF2F8",
                ),
                rx.vstack(
                    rx.text(
                        "Purchase Order Draft",
                        size="4",
                        weight="bold",
                        color="#0D0C22",
                        style={"fontFamily": "'Source Serif 4', Georgia, serif"},
                    ),
                    rx.text(
                        f"{CartState.cart_distinct_count} SKUS • {CartState.cart_total_items} UNITS",
                        font_size="10px",
                        color="#6E6D7A",
                        style={"fontFamily": "'IBM Plex Mono', monospace"},
                    ),
                    spacing="0",
                    align="start",
                ),
                spacing="2",
                align="center",
            ),
            rx.spacer(),
            rx.cond(
                ~CartState.show_cart_skeleton & ~CartState.is_cart_empty,
                rx.button(
                    "Clear",
                    size="1",
                    radius="full",
                    variant="soft",
                    color_scheme="gray",
                    on_click=CartState.clear_cart,
                    cursor="pointer",
                ),
                rx.fragment(),
            ),
            rx.icon_button(
                rx.icon("x", size=18),
                size="2",
                radius="full",
                variant="ghost",
                color_scheme="gray",
                on_click=CartState.close_mobile_cart,
                cursor="pointer",
            ),
            width="100%",
            align="center",
            padding_bottom="14px",
            border_bottom="1px solid #F3F3F6",
        ),
        rx.box(
            rx.cond(
                CartState.show_cart_skeleton,
                cart_panel_skeleton(3),
                rx.cond(
                    CartState.is_cart_empty,
                    rx.center(
                        rx.vstack(
                            rx.center(
                                rx.icon("shopping-bag", size=28, color="#EA4C89"),
                                width="56px",
                                height="56px",
                                border_radius="999px",
                                background="#FDF2F8",
                            ),
                            rx.text("Your PO Draft is empty", size="3", weight="bold", color="#0D0C22"),
                            rx.text(
                                "Click +1 or +5 on any item shot to start building your wholesale Purchase Order.",
                                size="2",
                                color="#6E6D7A",
                                text_align="center",
                                max_width="260px",
                            ),
                            spacing="2",
                            align="center",
                            padding_y="64px",
                        ),
                        width="100%",
                    ),
                    rx.vstack(
                        rx.foreach(CartState.cart_items, _cart_line_item),
                        spacing="2",
                        width="100%",
                    ),
                ),
            ),
            flex="1",
            min_height="0",
            width="100%",
            overflow_y="auto",
            padding_y="12px",
        ),
        rx.box(
            rx.form(
                rx.vstack(
                    rx.vstack(
                        rx.hstack(
                            rx.icon("map-pin", size=13, color="#EA4C89"),
                            rx.text("Receiving Address *", size="1", weight="bold", color="#0D0C22"),
                            rx.spacer(),
                            rx.button(
                                "Edit Profile",
                                type="button",
                                size="1",
                                radius="full",
                                variant="ghost",
                                color_scheme="crimson",
                                on_click=[CartState.close_mobile_cart, AuthState.open_onboarding_modal],
                                cursor="pointer",
                            ),
                            width="100%",
                            align="center",
                        ),
                        rx.hstack(
                            rx.input(
                                name="delivery_location",
                                placeholder="Receiving bay, floor, street...",
                                value=CartState.delivery_location,
                                on_change=CartState.set_delivery_location,
                                width="100%",
                                size="2",
                                style={"background": "#F8F7F4", "borderRadius": "10px"},
                            ),
                            rx.icon_button(
                                rx.icon("locate-fixed", size=14),
                                type="button",
                                size="2",
                                radius="full",
                                variant="soft",
                                color_scheme="gray",
                                title="Detect current GPS location",
                                loading=AuthState.is_detecting_location,
                                on_click=AuthState.request_browser_location,
                                cursor="pointer",
                            ),
                            spacing="2",
                            width="100%",
                            align="center",
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    rx.vstack(
                        rx.text("Settlement Terms *", size="1", weight="bold", color="#0D0C22"),
                        rx.select(
                            B2B_PAYMENT_TERMS,
                            value=CartState.payment_method,
                            on_change=CartState.set_payment_method,
                            size="2",
                            width="100%",
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    rx.input(
                        name="checkout_notes",
                        placeholder="PO Reference / Cost Center / Notes (optional)...",
                        value=CartState.checkout_notes,
                        on_change=CartState.set_checkout_notes,
                        width="100%",
                        size="2",
                        style={"background": "#F8F7F4", "borderRadius": "10px"},
                    ),
                    rx.hstack(
                        rx.skeleton(
                            rx.text(
                                f"INVOICE EST. ({CartState.cart_total_items} UNITS)",
                                font_size="11px",
                                weight="bold",
                                color="#6E6D7A",
                                style={"fontFamily": "'IBM Plex Mono', monospace"},
                            ),
                            loading=CartState.show_cart_skeleton,
                        ),
                        rx.spacer(),
                        rx.skeleton(
                            rx.text(
                                CartState.cart_grand_total_fmt,
                                size="5",
                                weight="bold",
                                color="#0D0C22",
                                style={"fontFamily": "'IBM Plex Mono', monospace"},
                            ),
                            loading=CartState.show_cart_skeleton,
                        ),
                        width="100%",
                        align="center",
                        padding_y="6px",
                    ),
                    rx.button(
                        rx.icon("file-check", size=15),
                        "Submit Purchase Order",
                        type="submit",
                        width="100%",
                        size="3",
                        radius="full",
                        disabled=CartState.show_cart_skeleton
                        | CartState.is_cart_empty
                        | CartState.is_checking_out,
                        loading=CartState.is_checking_out,
                        style=rx.cond(
                            CartState.show_cart_skeleton | CartState.is_cart_empty,
                            {
                                "background": "#F3F3F6",
                                "color": "#9E9EA7",
                                "cursor": "not-allowed",
                                "height": "46px",
                            },
                            {
                                "background": "#EA4C89",
                                "color": "#FFFFFF",
                                "fontWeight": "bold",
                                "cursor": "pointer",
                                "height": "46px",
                            },
                        ),
                    ),
                    spacing="2",
                    width="100%",
                ),
                on_submit=CartState.submit_checkout,
                width="100%",
            ),
            padding_top="14px",
            border_top="1px solid #F3F3F6",
            width="100%",
        ),
        width="100%",
        height="100%",
        spacing="0",
        overflow="hidden",
    )


def _po_draft_slideover_drawer() -> rx.Component:
    return rx.cond(
        CartState.mobile_cart_open,
        rx.box(
            rx.box(
                position="fixed",
                inset="0",
                background="rgba(13, 12, 34, 0.42)",
                backdrop_filter="blur(4px)",
                z_index="70",
                on_click=CartState.close_mobile_cart,
            ),
            rx.box(
                _po_draft_panel_inner(),
                position="fixed",
                top="0",
                right="0",
                width="min(430px, 94vw)",
                height="100dvh",
                padding="22px 20px",
                background="#FFFFFF",
                box_shadow="-16px 0 48px rgba(13, 12, 34, 0.16)",
                z_index="75",
            ),
        ),
        rx.fragment(),
    )


def _order_receipt_modal() -> rx.Component:
    """Formal B2B Purchase Order / Invoice Confirmation Modal in Dribbble aesthetic."""
    o = CartState.receipt_order
    return rx.dialog.root(
        rx.dialog.content(
            rx.vstack(
                rx.hstack(
                    rx.center(
                        rx.icon("file-check", size=20, color="#EA4C89"),
                        width="44px",
                        height="44px",
                        border_radius="14px",
                        background="#FDF2F8",
                        flex_shrink="0",
                    ),
                    rx.vstack(
                        rx.text(
                            "OFFICIAL PURCHASE ORDER / INVOICE",
                            font_size="10px",
                            weight="bold",
                            color="#EA4C89",
                            style={"fontFamily": "'IBM Plex Mono', monospace", "letterSpacing": "0.06em"},
                        ),
                        rx.hstack(
                            rx.dialog.title(
                                o["order_number"],
                                margin="0",
                                size="5",
                                color="#0D0C22",
                                style={"fontFamily": "'IBM Plex Mono', monospace"},
                            ),
                            rx.icon_button(
                                rx.icon("copy", size=12),
                                size="1",
                                radius="full",
                                variant="ghost",
                                color_scheme="gray",
                                title="Copy PO #",
                                on_click=[
                                    rx.set_clipboard(o["order_number"]),
                                    rx.toast.success("PO number copied"),
                                ],
                                cursor="pointer",
                            ),
                            rx.cond(
                                o["is_new_order"],
                                rx.badge("ISSUED", color_scheme="jade", variant="solid", size="1", radius="full"),
                                rx.fragment(),
                            ),
                            spacing="1",
                            align="center",
                        ),
                        rx.hstack(
                            rx.icon("clock", size=11, color="#6E6D7A"),
                            rx.text(o["created_at_fmt"], size="1", color="#6E6D7A"),
                            spacing="1",
                            align="center",
                        ),
                        spacing="0",
                        align="start",
                    ),
                    rx.spacer(),
                    order_status_badge(o),
                    width="100%",
                    align="center",
                    spacing="3",
                ),
                rx.divider(border_color="#F3F3F6"),
                rx.grid(
                    rx.vstack(
                        rx.text("SHIP TO / RECEIVING", font_size="10px", weight="bold", color="#6E6D7A", style={"fontFamily": "'IBM Plex Mono', monospace"}),
                        rx.text(o["customer_name"], size="2", weight="bold", color="#0D0C22"),
                        rx.text(o["delivery_location"], size="1", color="#3D3D4E"),
                        spacing="0",
                        align="start",
                    ),
                    rx.vstack(
                        rx.text("SETTLEMENT TERMS", font_size="10px", weight="bold", color="#6E6D7A", style={"fontFamily": "'IBM Plex Mono', monospace"}),
                        rx.badge(o["payment_method"], color_scheme="iris", variant="soft", radius="full", size="2"),
                        spacing="1",
                        align="start",
                    ),
                    columns=rx.breakpoints(initial="1", sm="2"),
                    spacing="3",
                    width="100%",
                    padding="12px 14px",
                    border_radius="14px",
                    background="#F8F7F4",
                ),
                rx.vstack(
                    rx.text("LINE ITEMS", font_size="10px", weight="bold", color="#6E6D7A", style={"fontFamily": "'IBM Plex Mono', monospace"}),
                    rx.text(o["items_summary"], size="2", color="#0D0C22", line_height="1.55"),
                    rx.cond(
                        o["notes"] != "",
                        rx.text(f"Reference / Notes: {o['notes']}", size="1", color="#6E6D7A"),
                        rx.fragment(),
                    ),
                    spacing="1",
                    align="start",
                    width="100%",
                ),
                rx.divider(border_color="#F3F3F6"),
                rx.hstack(
                    rx.text(f"Total Quantity: {o['total_items']} units", size="2", color="#6E6D7A"),
                    rx.spacer(),
                    rx.vstack(
                        rx.text("INVOICE TOTAL", font_size="10px", color="#6E6D7A", style={"fontFamily": "'IBM Plex Mono', monospace"}),
                        rx.text(
                            o["total_amount_fmt"],
                            size="5",
                            weight="bold",
                            color="#0D0C22",
                            style={"fontFamily": "'IBM Plex Mono', monospace"},
                        ),
                        spacing="0",
                        align="end",
                    ),
                    width="100%",
                    align="center",
                ),
                rx.hstack(
                    rx.cond(
                        o["status"] == "Processing",
                        rx.button(
                            rx.icon("check-check", size=14),
                            "Confirm Received",
                            radius="full",
                            color_scheme="jade",
                            variant="soft",
                            loading=CartState.completing_order_id == o["id"],
                            on_click=CartState.confirm_order_received(o["id"]),
                            cursor="pointer",
                        ),
                        rx.fragment(),
                    ),
                    rx.spacer(),
                    rx.dialog.close(
                        rx.button(
                            "Close",
                            radius="full",
                            variant="outline",
                            color_scheme="gray",
                            cursor="pointer",
                        ),
                    ),
                    rx.button(
                        rx.icon("file-text", size=14),
                        "All Purchase Orders",
                        radius="full",
                        style={
                            "background": "#0D0C22",
                            "color": "#FFFFFF",
                            "fontWeight": "bold",
                            "cursor": "pointer",
                        },
                        on_click=CartState.view_orders_from_receipt,
                    ),
                    align="center",
                    spacing="2",
                    wrap="wrap",
                    width="100%",
                    padding_top="4px",
                ),
                spacing="3",
                width="100%",
            ),
            max_width="510px",
            width="94vw",
            style=_DRIBBBLE_DIALOG_STYLE,
        ),
        open=CartState.show_receipt_modal,
        on_open_change=CartState.set_show_receipt_modal,
    )


def _shop_catalog_feed() -> rx.Component:
    """Dribbble Open-Air Editorial Hero + 3-Part Filter Bar + Frameless 4-Col Shot Cards / Quick-Order Table."""
    is_table_mode = InventoryState.shop_view_mode == "table"
    return rx.vstack(
        _product_detail_modal(),
        # Dribbble Centered Editorial Hero
        rx.center(
            rx.vstack(
                rx.box(
                    rx.hstack(
                        rx.box(width="7px", height="7px", border_radius="999px", background="#EA4C89"),
                        rx.text(
                            "B2B WHOLESALE PROCUREMENT • LIVE WAREHOUSE STOCK",
                            font_size="11px",
                            weight="bold",
                            color="#EA4C89",
                            style={"fontFamily": "'IBM Plex Mono', monospace", "letterSpacing": "0.06em"},
                        ),
                        spacing="2",
                        align="center",
                    ),
                    padding_x="14px",
                    padding_y="6px",
                    border_radius="999px",
                    background="#FDF2F8",
                ),
                rx.heading(
                    "Discover & source modern workspace supplies",
                    size=rx.breakpoints(initial="7", md="8"),
                    weight="bold",
                    color="#0D0C22",
                    text_align="center",
                    line_height="1.12",
                    max_width="680px",
                    style={"fontFamily": "'Source Serif 4', Georgia, serif", "letterSpacing": "-0.025em"},
                ),
                rx.text(
                    "Explore live bin availability, transparent wholesale unit pricing, and one-click Purchase Order drafting from our central bays.",
                    size="3",
                    color="#6E6D7A",
                    text_align="center",
                    max_width="580px",
                    line_height="1.6",
                ),
                rx.hstack(
                    rx.box(
                        rx.hstack(
                            rx.icon("file-check", size=13, color="#EA4C89"),
                            rx.text(f"Terms: {CartState.payment_method}", size="1", weight="bold", color="#0D0C22"),
                            spacing="1",
                            align="center",
                        ),
                        padding_x="12px",
                        padding_y="6px",
                        border_radius="999px",
                        background="#F8F7F4",
                        border="1px solid #E7E7E9",
                        cursor="pointer",
                        _hover={"border_color": "#0D0C22"},
                        on_click=AuthState.open_onboarding_modal,
                    ),
                    rx.box(
                        rx.hstack(
                            rx.icon("layers", size=13, color="#059669"),
                            rx.text(
                                f"{InventoryState.active_shop_items.length()} Active SKUs",
                                size="1",
                                weight="bold",
                                color="#0D0C22",
                                style={"fontFamily": "'IBM Plex Mono', monospace"},
                            ),
                            spacing="1",
                            align="center",
                        ),
                        padding_x="12px",
                        padding_y="6px",
                        border_radius="999px",
                        background="#F8F7F4",
                        border="1px solid #E7E7E9",
                    ),
                    spacing="2",
                    wrap="wrap",
                    justify="center",
                    padding_top="4px",
                ),
                spacing="3",
                align="center",
                width="100%",
                padding_y=rx.breakpoints(initial="12px", md="22px"),
            ),
            width="100%",
        ),
        # Mobile debounced pill search (desktop uses navbar pill search)
        rx.box(
            rx.hstack(
                rx.icon("search", size=15, color="#EA4C89", flex_shrink="0"),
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
                        },
                    ),
                    debounce_timeout=250,
                    force_notify_by_enter=True,
                    force_notify_on_blur=True,
                ),
                rx.cond(
                    InventoryState.search_query != "",
                    rx.icon_button(
                        rx.icon("x", size=13),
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
                align="center",
                spacing="2",
                width="100%",
                height="44px",
                padding_x="14px",
                border_radius="999px",
                background="#F3F3F6",
                border="1px solid #E7E7E9",
            ),
            display=rx.breakpoints(initial="block", lg="none"),
            width="100%",
        ),
        # Dribbble 3-Part Filter Bar: Sort (Left) | Category Pills (Center) | In Stock & View Toggle (Right)
        rx.flex(
            rx.select(
                SHOP_SORT_OPTIONS,
                value=InventoryState.shop_sort_by,
                on_change=InventoryState.set_shop_sort_by,
                size="2",
                radius="full",
            ),
            rx.hstack(
                rx.foreach(CATEGORIES, _category_pill),
                spacing="1",
                align="center",
                overflow_x="auto",
                max_width="100%",
                padding_y="2px",
            ),
            rx.hstack(
                rx.button(
                    rx.icon(rx.cond(InventoryState.shop_in_stock_only, "check", "sliders-horizontal"), size=13),
                    "In Stock",
                    size="2",
                    radius="full",
                    on_click=InventoryState.toggle_shop_in_stock_only,
                    style=rx.cond(
                        InventoryState.shop_in_stock_only,
                        {
                            "background": "#EA4C89",
                            "color": "#FFFFFF",
                            "fontWeight": "bold",
                            "cursor": "pointer",
                        },
                        {
                            "background": "#FFFFFF",
                            "color": "#0D0C22",
                            "border": "1px solid #E7E7E9",
                            "fontWeight": "medium",
                            "cursor": "pointer",
                        },
                    ),
                ),
                rx.hstack(
                    rx.button(
                        rx.icon("layout-grid", size=14),
                        "Shots",
                        size="1",
                        radius="full",
                        on_click=InventoryState.set_shop_view_mode("grid"),
                        style=rx.cond(
                            ~is_table_mode,
                            {
                                "background": "#0D0C22",
                                "color": "#FFFFFF",
                                "fontWeight": "bold",
                                "cursor": "pointer",
                            },
                            {
                                "background": "transparent",
                                "color": "#6E6D7A",
                                "cursor": "pointer",
                            },
                        ),
                    ),
                    rx.button(
                        rx.icon("table-2", size=14),
                        "Table",
                        size="1",
                        radius="full",
                        on_click=InventoryState.set_shop_view_mode("table"),
                        style=rx.cond(
                            is_table_mode,
                            {
                                "background": "#0D0C22",
                                "color": "#FFFFFF",
                                "fontWeight": "bold",
                                "cursor": "pointer",
                            },
                            {
                                "background": "transparent",
                                "color": "#6E6D7A",
                                "cursor": "pointer",
                            },
                        ),
                    ),
                    padding="3px",
                    border_radius="999px",
                    background="#F8F7F4",
                    border="1px solid #E7E7E9",
                    spacing="1",
                ),
                spacing="2",
                align="center",
                wrap="wrap",
                flex_shrink="0",
            ),
            direction=rx.breakpoints(initial="column", lg="row"),
            justify="between",
            align=rx.breakpoints(initial="stretch", lg="center"),
            gap="3",
            width="100%",
            padding_y="10px",
            border_bottom="1px solid #F3F3F6",
        ),
        # Catalog Content: Frameless 4-Column Dribbble Shot Grid (Default) OR Quick-Order Table
        rx.cond(
            InventoryState.show_initial_skeleton,
            rx.cond(is_table_mode, inventory_table_skeleton(6), product_grid_skeleton(8)),
            rx.cond(
                InventoryState.active_shop_items.length() > 0,
                rx.cond(
                    is_table_mode,
                    rx.box(
                        rx.box(
                            rx.table.root(
                                rx.table.header(
                                    rx.table.row(
                                        rx.table.column_header_cell("Item & Specification"),
                                        rx.table.column_header_cell("SKU / Bin / Category"),
                                        rx.table.column_header_cell("Supplier"),
                                        rx.table.column_header_cell("Warehouse Availability"),
                                        rx.table.column_header_cell("Wholesale Price"),
                                        rx.table.column_header_cell("Quick-Order"),
                                    ),
                                    style={"background": "#F8F7F4"},
                                ),
                                rx.table.body(
                                    rx.foreach(
                                        InventoryState.active_shop_items,
                                        _render_quick_order_table_row,
                                    )
                                ),
                                width="100%",
                                min_width="860px",
                            ),
                            width="100%",
                            overflow_x="auto",
                        ),
                        border_radius="16px",
                        background="#FFFFFF",
                        border="1px solid #E7E7E9",
                        box_shadow="0 4px 20px rgba(13, 12, 34, 0.04)",
                        overflow="hidden",
                        width="100%",
                    ),
                    rx.grid(
                        rx.foreach(InventoryState.active_shop_items, _wholesale_product_card),
                        columns=rx.breakpoints(initial="1", sm="2", lg="3", xl="4"),
                        spacing="5",
                        width="100%",
                        padding_top="6px",
                    ),
                ),
                rx.center(
                    rx.vstack(
                        rx.center(
                            rx.icon("package-x", size=28, color="#EA4C89"),
                            width="56px",
                            height="56px",
                            border_radius="999px",
                            background="#FDF2F8",
                        ),
                        rx.text("No supplies match your filters", size="3", weight="bold", color="#0D0C22"),
                        rx.text(
                            "Try switching categories or clearing your search query.",
                            size="2",
                            color="#6E6D7A",
                        ),
                        rx.button(
                            "Reset Filters",
                            size="2",
                            radius="full",
                            style={"background": "#0D0C22", "color": "#FFFFFF", "cursor": "pointer"},
                            on_click=InventoryState.reset_filters,
                        ),
                        spacing="2",
                        align="center",
                        padding="56px 24px",
                    ),
                    width="100%",
                    background="#F8F7F4",
                    border_radius="20px",
                ),
            ),
        ),
        padding=rx.breakpoints(initial="16px 16px 40px", sm="20px 28px 48px", lg="24px 36px 56px"),
        spacing="5",
        width="100%",
        max_width="1480px",
        margin_x="auto",
    )


def _order_step_dot(label: str, reached: rx.Var[bool]) -> rx.Component:
    return rx.hstack(
        rx.box(
            width="8px",
            height="8px",
            border_radius="999px",
            background=rx.cond(reached, "#EA4C89", "#E7E7E9"),
        ),
        rx.text(
            label,
            size="1",
            weight=rx.cond(reached, "bold", "regular"),
            color=rx.cond(reached, "#0D0C22", "#6E6D7A"),
        ),
        spacing="1",
        align="center",
    )


def _order_progress_stepper(order: OrderRecord) -> rx.Component:
    s = order["status"]
    step1 = True
    step2 = (s == "Processing") | (s == "Completed")
    step3 = s == "Completed"
    return rx.cond(
        s != "Cancelled",
        rx.hstack(
            _order_step_dot("PO Issued", step1),
            rx.box(
                width="20px",
                height="2px",
                border_radius="999px",
                background=rx.cond(step2, "#EA4C89", "#E7E7E9"),
            ),
            _order_step_dot("Approved / Packing", step2),
            rx.box(
                width="20px",
                height="2px",
                border_radius="999px",
                background=rx.cond(step3, "#EA4C89", "#E7E7E9"),
            ),
            _order_step_dot("Fulfilled", step3),
            spacing="2",
            align="center",
            wrap="wrap",
            padding_top="4px",
        ),
        rx.fragment(),
    )


def _user_order_filter_tab(label: str) -> rx.Component:
    selected = CartState.user_order_status_filter == label
    return rx.button(
        label,
        size="1",
        radius="full",
        on_click=CartState.set_user_order_status_filter(label),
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


def _user_order_card(order: OrderRecord) -> rx.Component:
    is_cancelling_this = CartState.cancelling_order_id == order["id"]
    is_completing_this = CartState.completing_order_id == order["id"]
    is_order_busy = is_cancelling_this | is_completing_this
    status_changed = InventoryState.order_status_changed_ids.contains(order["id"])
    return rx.box(
        rx.flex(
            rx.vstack(
                rx.hstack(
                    rx.text(
                        order["order_number"],
                        weight="bold",
                        size="3",
                        color="#0D0C22",
                        style={"fontFamily": "'IBM Plex Mono', monospace"},
                        cursor="pointer",
                        _hover={"color": "#EA4C89"},
                        on_click=CartState.open_order_receipt(order),
                    ),
                    rx.cond(
                        order["is_new_order"],
                        rx.badge("NEW", color_scheme="crimson", variant="solid", size="1", radius="full"),
                        rx.fragment(),
                    ),
                    rx.skeleton(
                        rx.box(
                            order_status_badge(order),
                            display="inline-flex",
                            border_radius="999px",
                            box_shadow=rx.cond(
                                status_changed, "0 0 0 2px rgba(234, 76, 137, 0.5)", "none"
                            ),
                        ),
                        loading=is_order_busy,
                    ),
                    rx.badge(
                        order["payment_method"],
                        color_scheme="iris",
                        variant="soft",
                        radius="full",
                        size="1",
                    ),
                    spacing="2",
                    align="center",
                    wrap="wrap",
                ),
                rx.hstack(
                    rx.icon("clock", size=12, color="#6E6D7A"),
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
                rx.text(order["items_summary"], size="2", color="#0D0C22"),
                rx.hstack(
                    rx.icon("map-pin", size=13, color="#EA4C89"),
                    rx.text(
                        f"Ship to: {order['delivery_location']}",
                        size="1",
                        weight="medium",
                        color="#3D3D4E",
                    ),
                    spacing="1",
                    align="center",
                ),
                _order_progress_stepper(order),
                rx.cond(
                    order["notes"] != "",
                    rx.text(order["notes"], size="1", color="#6E6D7A"),
                    rx.fragment(),
                ),
                spacing="1",
                align="start",
                flex="1",
                min_width="0",
            ),
            rx.vstack(
                rx.text(
                    f"{order['total_items']} UNITS",
                    font_size="10px",
                    color="#6E6D7A",
                    style={"fontFamily": "'IBM Plex Mono', monospace"},
                ),
                rx.text(
                    order["total_amount_fmt"],
                    size="4",
                    weight="bold",
                    color="#0D0C22",
                    style={"fontFamily": "'IBM Plex Mono', monospace"},
                ),
                rx.hstack(
                    rx.button(
                        rx.icon("file-text", size=12),
                        "Invoice",
                        size="1",
                        radius="full",
                        variant="outline",
                        color_scheme="gray",
                        on_click=CartState.open_order_receipt(order),
                        cursor="pointer",
                    ),
                    rx.match(
                        order["status"],
                        (
                            "Pending",
                            rx.button(
                                rx.icon("ban", size=12),
                                "Cancel PO",
                                size="1",
                                radius="full",
                                variant="soft",
                                color_scheme="crimson",
                                loading=is_cancelling_this,
                                disabled=is_cancelling_this,
                                on_click=CartState.cancel_user_order(order["id"]),
                                cursor="pointer",
                            ),
                        ),
                        (
                            "Processing",
                            rx.button(
                                rx.icon("check-check", size=12),
                                "Confirm Received",
                                size="1",
                                radius="full",
                                style={
                                    "background": "#0D0C22",
                                    "color": "#FFFFFF",
                                    "fontWeight": "bold",
                                    "cursor": "pointer",
                                },
                                loading=is_completing_this,
                                disabled=is_completing_this,
                                on_click=CartState.confirm_order_received(order["id"]),
                            ),
                        ),
                        (
                            "Completed",
                            rx.button(
                                rx.icon("rotate-ccw", size=12),
                                "Reorder PO",
                                size="1",
                                radius="full",
                                variant="soft",
                                color_scheme="crimson",
                                on_click=CartState.reorder_from_past_order(order["id"]),
                                cursor="pointer",
                            ),
                        ),
                        (
                            "Cancelled",
                            rx.button(
                                rx.icon("rotate-ccw", size=12),
                                "Reorder PO",
                                size="1",
                                radius="full",
                                variant="soft",
                                color_scheme="crimson",
                                on_click=CartState.reorder_from_past_order(order["id"]),
                                cursor="pointer",
                            ),
                        ),
                        rx.fragment(),
                    ),
                    spacing="2",
                    align="center",
                    wrap="wrap",
                ),
                spacing="2",
                align=rx.breakpoints(initial="start", sm="end"),
                flex_shrink="0",
            ),
            direction=rx.breakpoints(initial="column", sm="row"),
            justify="between",
            align=rx.breakpoints(initial="stretch", sm="center"),
            gap="3",
            width="100%",
        ),
        padding="18px 20px",
        border_radius="16px",
        background="#FFFFFF",
        border="1px solid #E7E7E9",
        box_shadow="0 4px 16px rgba(13, 12, 34, 0.03)",
        width="100%",
    )


def _user_orders_feed() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.vstack(
                rx.text(
                    "PROCUREMENT ORDER HISTORY",
                    font_size="10px",
                    weight="bold",
                    color="#EA4C89",
                    style={"fontFamily": "'IBM Plex Mono', monospace", "letterSpacing": "0.08em"},
                ),
                rx.heading(
                    "Issued Purchase Orders",
                    size="7",
                    weight="bold",
                    color="#0D0C22",
                    style={"fontFamily": "'Source Serif 4', Georgia, serif"},
                ),
                spacing="0",
                align="start",
            ),
            rx.spacer(),
            rx.button(
                rx.icon("arrow-left", size=14),
                "Explore Supplies",
                size="2",
                radius="full",
                variant="outline",
                color_scheme="gray",
                on_click=CartState.set_shop_active_tab("catalog"),
                cursor="pointer",
            ),
            width="100%",
            align="center",
        ),
        rx.box(
            rx.flex(
                rx.hstack(
                    rx.foreach(USER_ORDER_STATUS_FILTERS, _user_order_filter_tab),
                    spacing="2",
                    wrap="wrap",
                ),
                rx.select(
                    USER_ORDER_SORT_OPTIONS,
                    value=CartState.user_order_sort_by,
                    on_change=CartState.set_user_order_sort_by,
                    size="2",
                    radius="full",
                ),
                direction=rx.breakpoints(initial="column", sm="row"),
                justify="between",
                align=rx.breakpoints(initial="stretch", sm="center"),
                gap="3",
                width="100%",
            ),
            padding="14px 18px",
            border_radius="16px",
            background="#F8F7F4",
            width="100%",
        ),
        rx.cond(
            CartState.show_orders_skeleton,
            orders_feed_skeleton(3),
            rx.cond(
                CartState.paginated_user_orders.length() > 0,
                rx.vstack(
                    rx.foreach(CartState.paginated_user_orders, _user_order_card),
                    pagination_bar(
                        CartState.user_order_page,
                        CartState.user_order_total_pages,
                        CartState.prev_user_order_page,
                        CartState.next_user_order_page,
                    ),
                    spacing="3",
                    width="100%",
                ),
                rx.center(
                    rx.vstack(
                        rx.center(
                            rx.icon("file-text", size=28, color="#EA4C89"),
                            width="56px",
                            height="56px",
                            border_radius="999px",
                            background="#FDF2F8",
                        ),
                        rx.text("No Purchase Orders issued yet", size="3", weight="bold", color="#0D0C22"),
                        rx.text(
                            "Browse the supply catalog to draft and submit your first Purchase Order.",
                            size="2",
                            color="#6E6D7A",
                        ),
                        spacing="2",
                        align="center",
                        padding="52px 24px",
                    ),
                    width="100%",
                    background="#F8F7F4",
                    border_radius="20px",
                ),
            ),
        ),
        padding=rx.breakpoints(initial="16px 16px 40px", sm="24px 28px 48px", lg="28px 36px 56px"),
        spacing="5",
        width="100%",
        max_width="1120px",
        margin_x="auto",
    )


def _user_shop_shell() -> rx.Component:
    return rx.flex(
        rx.script(PROCUREMENT_HELPER_SCRIPT),
        mobile_top_navbar("shop"),
        mobile_nav_drawer("shop"),
        reflexstock_top_header("shop"),
        _po_draft_slideover_drawer(),
        _user_onboarding_modal(),
        _order_receipt_modal(),
        rx.box(
            rx.cond(
                CartState.shop_active_tab == "catalog",
                _shop_catalog_feed(),
                _user_orders_feed(),
            ),
            id="reflexstock-shop-scroll-container",
            flex="1",
            min_width="0",
            min_height="0",
            width="100%",
            overflow_y="auto",
            overflow_x="hidden",
            background="#FFFFFF",
        ),
        direction="column",
        width="100%",
        max_width="100vw",
        height="100dvh",
        overflow="hidden",
        background="#FFFFFF",
    )


def user_shop_page() -> rx.Component:
    return authenticated_route_guard(_user_shop_shell())
