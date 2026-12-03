import reflex as rx
from .state import (
    AuthState,
    CartItem,
    CartState,
    InventoryState,
    OrderItem,
    ProductItem,
)


def navbar() -> rx.Component:
    return rx.box(
        rx.hstack(
            rx.hstack(
                rx.box(
                    rx.icon("package", size=20, color="#059669"),
                    padding="0.45rem",
                    border_radius="10px",
                    background="#ecfdf5",
                ),
                rx.heading("ReflexStock Pro", size="5", weight="bold"),
                rx.badge(
                    AuthState.current_role.upper(),
                    color_scheme=rx.cond(
                        AuthState.current_role == "admin", "jade", "teal"
                    ),
                    variant="soft",
                ),
                align="center",
                spacing="3",
            ),
            rx.spacer(),
            rx.cond(
                AuthState.current_role == "admin",
                rx.hstack(
                    rx.link(
                        rx.button(
                            rx.icon("layout-dashboard", size=15),
                            "Admin Panel",
                            size="2",
                            variant="surface",
                            color_scheme="jade",
                        ),
                        href="/admin",
                    ),
                    rx.link(
                        rx.button(
                            rx.icon("shopping-bag", size=15),
                            "Shop View",
                            size="2",
                            variant="surface",
                            color_scheme="teal",
                        ),
                        href="/shop",
                    ),
                    spacing="2",
                ),
            ),
            rx.hstack(
                rx.text(
                    "Signed in as ",
                    rx.text.strong(AuthState.current_username),
                    size="2",
                    color="gray",
                    display=rx.breakpoints(initial="none", sm="block"),
                ),
                rx.button(
                    rx.icon("log-out", size=16),
                    "Logout",
                    variant="soft",
                    color_scheme="red",
                    size="2",
                    on_click=AuthState.logout,
                ),
                align="center",
                spacing="3",
            ),
            width="100%",
            max_width="1240px",
            margin="0 auto",
            padding_x="1.5rem",
            padding_y="0.85rem",
            align="center",
        ),
        width="100%",
        border_bottom="1px solid #e2e8f0",
        background="white",
        position="sticky",
        top="0",
        z_index="10",
    )


def stat_card(title: str, value: rx.Var, icon_name: str, color: str) -> rx.Component:
    return rx.card(
        rx.hstack(
            rx.vstack(
                rx.text(title, size="2", color="gray", weight="medium"),
                rx.heading(value, size="6", weight="bold"),
                spacing="1",
                align="start",
            ),
            rx.spacer(),
            rx.box(
                rx.icon(icon_name, size=22),
                padding="0.7rem",
                border_radius="12px",
                background=f"var(--{color}-3)",
                color=f"var(--{color}-11)",
            ),
            align="center",
            width="100%",
        ),
        padding="1.15rem",
        background="white",
    )


def product_form_modal() -> rx.Component:
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title(
                rx.cond(
                    InventoryState.is_editing,
                    "Edit Inventory Item",
                    "Add New Inventory Item",
                )
            ),
            rx.dialog.description(
                "Configure item details, pricing, stock count, and automatic alert thresholds.",
                size="2",
                margin_bottom="1rem",
            ),
            rx.vstack(
                rx.text("Product Name", size="2", weight="medium"),
                rx.input(
                    placeholder="e.g., Mechanical Keyboard",
                    value=InventoryState.form_name,
                    on_change=InventoryState.set_form_name,
                    width="100%",
                ),
                rx.text("Category", size="2", weight="medium"),
                rx.select(
                    ["Electronics", "Accessories", "Office Supplies", "General"],
                    value=InventoryState.form_category,
                    on_change=InventoryState.set_form_category,
                    width="100%",
                ),
                rx.text("Short Description", size="2", weight="medium"),
                rx.text_area(
                    placeholder="Brief product details shown in the storefront...",
                    value=InventoryState.form_description,
                    on_change=InventoryState.set_form_description,
                    rows="2",
                    width="100%",
                ),
                rx.hstack(
                    rx.vstack(
                        rx.text("Unit Price ($)", size="2", weight="medium"),
                        rx.input(
                            placeholder="0.00",
                            value=InventoryState.form_price,
                            on_change=InventoryState.set_form_price,
                            width="100%",
                        ),
                        width="50%",
                    ),
                    rx.vstack(
                        rx.text("Current Stock", size="2", weight="medium"),
                        rx.input(
                            placeholder="10",
                            value=InventoryState.form_stock,
                            on_change=InventoryState.set_form_stock,
                            width="100%",
                        ),
                        width="50%",
                    ),
                    width="100%",
                    spacing="3",
                ),
                rx.hstack(
                    rx.vstack(
                        rx.text("Low-Stock Threshold", size="2", weight="medium"),
                        rx.input(
                            value=InventoryState.form_low_threshold,
                            on_change=InventoryState.set_form_low_threshold,
                            width="100%",
                        ),
                        width="50%",
                    ),
                    rx.vstack(
                        rx.text("Over-Stock Threshold", size="2", weight="medium"),
                        rx.input(
                            value=InventoryState.form_over_threshold,
                            on_change=InventoryState.set_form_over_threshold,
                            width="100%",
                        ),
                        width="50%",
                    ),
                    width="100%",
                    spacing="3",
                ),
                rx.hstack(
                    rx.dialog.close(
                        rx.button("Cancel", variant="soft", color_scheme="gray")
                    ),
                    rx.button(
                        "Save Product",
                        color_scheme="jade",
                        on_click=InventoryState.save_product,
                    ),
                    justify="end",
                    width="100%",
                    spacing="3",
                    margin_top="1rem",
                ),
                spacing="2",
                width="100%",
            ),
            max_width="480px",
        ),
        open=InventoryState.modal_open,
        on_open_change=InventoryState.set_modal_open,
    )


def delete_confirm_modal() -> rx.Component:
    return rx.alert_dialog.root(
        rx.alert_dialog.content(
            rx.alert_dialog.title("Delete Product Permanently?"),
            rx.alert_dialog.description(
                "Are you sure you want to permanently delete ",
                rx.text.strong(InventoryState.delete_target_name),
                "? If you only want to hide it from the storefront, use Archive instead.",
            ),
            rx.hstack(
                rx.alert_dialog.cancel(
                    rx.button("Cancel", variant="soft", color_scheme="gray")
                ),
                rx.alert_dialog.action(
                    rx.button(
                        "Yes, Delete",
                        color_scheme="red",
                        on_click=InventoryState.confirm_delete_product,
                    )
                ),
                justify="end",
                spacing="3",
                margin_top="1rem",
            ),
        ),
        open=InventoryState.delete_modal_open,
        on_open_change=InventoryState.set_delete_modal_open,
    )


def admin_product_row(item: ProductItem) -> rx.Component:
    return rx.table.row(
        rx.table.cell(rx.text(f"#{item.id}", color="gray")),
        rx.table.cell(
            rx.vstack(
                rx.hstack(
                    rx.text(item.name, weight="bold"),
                    rx.cond(
                        item.is_archived,
                        rx.badge(
                            "Archived", color_scheme="gray", variant="solid", size="1"
                        ),
                    ),
                    align="center",
                    spacing="2",
                ),
                rx.cond(
                    item.description != "",
                    rx.text(item.description, size="1", color="gray"),
                ),
                spacing="0",
                align="start",
            )
        ),
        rx.table.cell(rx.badge(item.category, variant="outline", color_scheme="gray")),
        rx.table.cell(rx.text(item.price_display, weight="medium")),
        rx.table.cell(
            rx.hstack(
                rx.button(
                    "-",
                    size="1",
                    variant="soft",
                    on_click=InventoryState.adjust_stock(item.id, -1),
                ),
                rx.text(item.stock, weight="bold", min_width="28px", text_align="center"),
                rx.button(
                    "+",
                    size="1",
                    variant="soft",
                    on_click=InventoryState.adjust_stock(item.id, 1),
                ),
                align="center",
                spacing="2",
            )
        ),
        rx.table.cell(
            rx.badge(
                item.stock_status,
                color_scheme=item.badge_color,
                variant="soft",
            )
        ),
        rx.table.cell(
            rx.hstack(
                rx.button(
                    rx.icon("pencil", size=14),
                    "Edit",
                    size="1",
                    variant="soft",
                    color_scheme="jade",
                    on_click=InventoryState.open_edit_modal(item.id),
                ),
                rx.button(
                    rx.icon(
                        rx.cond(item.is_archived, "archive-restore", "archive"),
                        size=14,
                    ),
                    rx.cond(item.is_archived, "Restore", "Archive"),
                    size="1",
                    variant="soft",
                    color_scheme=rx.cond(item.is_archived, "teal", "amber"),
                    on_click=InventoryState.toggle_archive_product(item.id),
                ),
                rx.button(
                    rx.icon("trash-2", size=14),
                    size="1",
                    variant="soft",
                    color_scheme="red",
                    on_click=InventoryState.prompt_delete_product(item.id, item.name),
                ),
                spacing="2",
            )
        ),
        opacity=rx.cond(item.is_archived, "0.65", "1"),
    )


def admin_order_row(order: OrderItem) -> rx.Component:
    return rx.table.row(
        rx.table.cell(rx.text(f"#{order.id}", weight="bold")),
        rx.table.cell(rx.text(order.username, weight="medium")),
        rx.table.cell(order.items_summary),
        rx.table.cell(rx.text(order.total_display, weight="bold")),
        rx.table.cell(rx.text(order.created_at, size="2")),
        rx.table.cell(
            rx.badge(
                order.status,
                color_scheme="jade",
                variant="soft",
            )
        ),
    )


def admin_view() -> rx.Component:
    return rx.vstack(
        navbar(),
        product_form_modal(),
        delete_confirm_modal(),
        rx.box(
            rx.vstack(
                rx.flex(
                    rx.vstack(
                        rx.heading("Admin Inventory & Checkout Logs", size="7"),
                        rx.text(
                            "Manage stock thresholds, CRUD operations, archiving, and incoming customer checkouts.",
                            color="gray",
                        ),
                        spacing="1",
                        align="start",
                    ),
                    rx.spacer(),
                    rx.button(
                        rx.icon("plus", size=16),
                        "Add Product",
                        color_scheme="jade",
                        on_click=InventoryState.open_create_modal,
                    ),
                    direction=rx.breakpoints(initial="column", md="row"),
                    gap="1rem",
                    width="100%",
                    align="center",
                ),
                rx.grid(
                    stat_card(
                        "Active Products",
                        InventoryState.total_products_count,
                        "boxes",
                        "jade",
                    ),
                    stat_card(
                        "Low / Out of Stock",
                        InventoryState.low_stock_count,
                        "triangle-alert",
                        "amber",
                    ),
                    stat_card(
                        "Over-Stock Items",
                        InventoryState.over_stock_count,
                        "archive",
                        "blue",
                    ),
                    stat_card(
                        "Checkout Logs",
                        InventoryState.total_orders_count,
                        "shopping-bag",
                        "teal",
                    ),
                    columns=rx.breakpoints(initial="1", sm="2", lg="4"),
                    spacing="4",
                    width="100%",
                ),
                rx.tabs.root(
                    rx.tabs.list(
                        rx.tabs.trigger("Inventory Management (CRUD)", value="inventory"),
                        rx.tabs.trigger("Incoming Checkout Logs", value="orders"),
                    ),
                    rx.tabs.content(
                        rx.card(
                            rx.vstack(
                                rx.flex(
                                    rx.input(
                                        placeholder="Search by product name, category, or description...",
                                        value=InventoryState.search_query,
                                        on_change=InventoryState.set_search_query,
                                        width=rx.breakpoints(initial="100%", sm="340px"),
                                    ),
                                    rx.select(
                                        [
                                            "All",
                                            "In Stock",
                                            "Low Stock",
                                            "Over-Stock",
                                            "Out of Stock",
                                            "Archived",
                                        ],
                                        value=InventoryState.status_filter,
                                        on_change=InventoryState.set_status_filter,
                                    ),
                                    direction=rx.breakpoints(initial="column", sm="row"),
                                    gap="0.75rem",
                                    width="100%",
                                ),
                                rx.box(
                                    rx.table.root(
                                        rx.table.header(
                                            rx.table.row(
                                                rx.table.column_header_cell("ID"),
                                                rx.table.column_header_cell("Product"),
                                                rx.table.column_header_cell("Category"),
                                                rx.table.column_header_cell("Price"),
                                                rx.table.column_header_cell("Stock"),
                                                rx.table.column_header_cell("Status Tag"),
                                                rx.table.column_header_cell("Actions"),
                                            )
                                        ),
                                        rx.table.body(
                                            rx.foreach(
                                                InventoryState.filtered_products,
                                                admin_product_row,
                                            )
                                        ),
                                        width="100%",
                                    ),
                                    width="100%",
                                    overflow_x="auto",
                                ),
                                spacing="4",
                                width="100%",
                            ),
                            padding="1.25rem",
                            margin_top="1rem",
                            background="white",
                        ),
                        value="inventory",
                    ),
                    rx.tabs.content(
                        rx.card(
                            rx.box(
                                rx.table.root(
                                    rx.table.header(
                                        rx.table.row(
                                            rx.table.column_header_cell("Order #"),
                                            rx.table.column_header_cell("Customer"),
                                            rx.table.column_header_cell("Items Purchased"),
                                            rx.table.column_header_cell("Total"),
                                            rx.table.column_header_cell("Timestamp"),
                                            rx.table.column_header_cell("Status"),
                                        )
                                    ),
                                    rx.table.body(
                                        rx.foreach(
                                            InventoryState.orders,
                                            admin_order_row,
                                        )
                                    ),
                                    width="100%",
                                ),
                                width="100%",
                                overflow_x="auto",
                            ),
                            padding="1.25rem",
                            margin_top="1rem",
                            background="white",
                        ),
                        value="orders",
                    ),
                    default_value="inventory",
                    width="100%",
                ),
                spacing="5",
                width="100%",
            ),
            width="100%",
            max_width="1240px",
            margin="0 auto",
            padding="1.5rem",
        ),
        width="100%",
        min_height="100vh",
        background="#f8fafc",
    )


def shop_product_card(item: ProductItem) -> rx.Component:
    return rx.card(
        rx.vstack(
            rx.hstack(
                rx.badge(item.category, variant="outline", color_scheme="gray"),
                rx.spacer(),
                rx.badge(
                    item.stock_status,
                    color_scheme=item.badge_color,
                    variant="soft",
                ),
                width="100%",
            ),
            rx.heading(item.name, size="4", margin_top="0.25rem"),
            rx.cond(
                item.description != "",
                rx.text(item.description, size="2", color="gray"),
            ),
            rx.spacer(),
            rx.hstack(
                rx.text(item.price_display, size="5", weight="bold", color="#059669"),
                rx.spacer(),
                rx.text(f"{item.stock} available", size="2", color="gray"),
                width="100%",
                align="center",
                padding_top="0.25rem",
            ),
            rx.button(
                rx.icon("shopping-cart", size=16),
                rx.cond(item.stock > 0, "Add to Cart", "Out of Stock"),
                width="100%",
                color_scheme="jade",
                disabled=item.stock <= 0,
                on_click=CartState.add_to_cart(item.id),
                margin_top="0.4rem",
            ),
            spacing="2",
            align="start",
            width="100%",
            height="100%",
        ),
        padding="1.15rem",
        background="white",
    )


def cart_item_row(item: CartItem) -> rx.Component:
    return rx.box(
        rx.hstack(
            rx.vstack(
                rx.text(item.name, weight="bold", size="2"),
                rx.text(f"{item.price_display} each", size="1", color="gray"),
                spacing="1",
                align="start",
            ),
            rx.spacer(),
            rx.hstack(
                rx.button(
                    "-",
                    size="1",
                    variant="soft",
                    on_click=CartState.update_quantity(item.product_id, -1),
                ),
                rx.text(item.quantity, size="2", weight="bold"),
                rx.button(
                    "+",
                    size="1",
                    variant="soft",
                    on_click=CartState.update_quantity(item.product_id, 1),
                ),
                rx.text(
                    item.subtotal_display,
                    size="2",
                    weight="bold",
                    min_width="64px",
                    text_align="right",
                ),
                rx.button(
                    rx.icon("x", size=14),
                    size="1",
                    variant="ghost",
                    color_scheme="red",
                    on_click=CartState.remove_from_cart(item.product_id),
                ),
                align="center",
                spacing="2",
            ),
            width="100%",
            align="center",
        ),
        padding_y="0.6rem",
        border_bottom="1px solid #f1f5f9",
        width="100%",
    )


def user_shop_view() -> rx.Component:
    return rx.vstack(
        navbar(),
        rx.box(
            rx.flex(
                # Left: Product Catalog
                rx.vstack(
                    rx.flex(
                        rx.vstack(
                            rx.heading("Product Catalog", size="6"),
                            rx.text(
                                "Browse live inventory and add items to your cart.",
                                color="gray",
                                size="2",
                            ),
                            spacing="1",
                            align="start",
                        ),
                        rx.spacer(),
                        rx.input(
                            placeholder="Search items...",
                            value=InventoryState.search_query,
                            on_change=InventoryState.set_search_query,
                            width=rx.breakpoints(initial="100%", sm="240px"),
                        ),
                        direction=rx.breakpoints(initial="column", sm="row"),
                        gap="0.75rem",
                        width="100%",
                        align="center",
                    ),
                    rx.grid(
                        rx.foreach(
                            InventoryState.active_shop_products,
                            shop_product_card,
                        ),
                        columns=rx.breakpoints(initial="1", md="2"),
                        spacing="4",
                        width="100%",
                    ),
                    width=rx.breakpoints(initial="100%", lg="64%"),
                    spacing="4",
                ),
                # Right: Shopping Cart & Checkout
                rx.card(
                    rx.vstack(
                        rx.hstack(
                            rx.icon("shopping-bag", size=20, color="#059669"),
                            rx.heading("Your Cart", size="5"),
                            rx.spacer(),
                            rx.badge(
                                f"{CartState.cart_count} items",
                                color_scheme="jade",
                                variant="soft",
                            ),
                            width="100%",
                            align="center",
                        ),
                        rx.divider(),
                        rx.cond(
                            CartState.cart_count > 0,
                            rx.vstack(
                                rx.foreach(CartState.cart, cart_item_row),
                                rx.hstack(
                                    rx.text("Total Amount", weight="bold", size="4"),
                                    rx.spacer(),
                                    rx.text(
                                        CartState.cart_total_display,
                                        weight="bold",
                                        size="5",
                                        color="#059669",
                                    ),
                                    width="100%",
                                    padding_top="0.5rem",
                                ),
                                rx.button(
                                    rx.icon("circle-check", size=18),
                                    "Complete Checkout",
                                    width="100%",
                                    size="3",
                                    color_scheme="jade",
                                    on_click=CartState.checkout,
                                    margin_top="0.5rem",
                                ),
                                width="100%",
                                spacing="2",
                            ),
                            rx.center(
                                rx.text(
                                    "Your cart is empty. Add items from the catalog.",
                                    color="gray",
                                    size="2",
                                ),
                                padding_y="2.5rem",
                                width="100%",
                            ),
                        ),
                        width="100%",
                        spacing="3",
                    ),
                    width=rx.breakpoints(initial="100%", lg="36%"),
                    padding="1.25rem",
                    background="white",
                    position="sticky",
                    top="5rem",
                ),
                direction=rx.breakpoints(initial="column", lg="row"),
                align="start",
                gap="1.5rem",
                width="100%",
            ),
            width="100%",
            max_width="1240px",
            margin="0 auto",
            padding="1.5rem",
        ),
        width="100%",
        min_height="100vh",
        background="#f8fafc",
    )


def login_view() -> rx.Component:
    return rx.center(
        rx.card(
            rx.vstack(
                rx.hstack(
                    rx.box(
                        rx.icon("package", size=24, color="#059669"),
                        padding="0.5rem",
                        border_radius="12px",
                        background="#ecfdf5",
                    ),
                    rx.heading("ReflexStock Pro", size="6"),
                    align="center",
                    spacing="3",
                ),
                rx.text(
                    "Inventory & Shopping Cart System",
                    color="gray",
                    size="2",
                ),
                rx.vstack(
                    rx.text("Username", size="2", weight="medium"),
                    rx.input(
                        placeholder="Enter username",
                        value=AuthState.username_input,
                        on_change=AuthState.set_username_input,
                        width="100%",
                    ),
                    rx.text("Password", size="2", weight="medium"),
                    rx.input(
                        type="password",
                        placeholder="Enter password",
                        value=AuthState.password_input,
                        on_change=AuthState.set_password_input,
                        width="100%",
                    ),
                    rx.button(
                        "Sign In",
                        width="100%",
                        color_scheme="jade",
                        size="3",
                        on_click=AuthState.handle_login,
                        margin_top="0.5rem",
                    ),
                    width="100%",
                    spacing="2",
                ),
                rx.callout(
                    "Demo Accounts — Admin: admin / admin123 | User: user / user123",
                    icon="info",
                    color_scheme="jade",
                    size="1",
                    width="100%",
                ),
                spacing="4",
                align="center",
                width="100%",
            ),
            width="100%",
            max_width="420px",
            padding="2rem",
            background="white",
        ),
        width="100%",
        min_height="100vh",
        background="#f8fafc",
        padding="1rem",
    )