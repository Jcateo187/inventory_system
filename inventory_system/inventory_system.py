import reflex as rx
from .components import admin_view, login_view, user_shop_view
from .state import AuthState, InventoryState


def index_page() -> rx.Component:
    return rx.center(rx.spinner(size="3"), height="100vh")


def login_page() -> rx.Component:
    return login_view()


def admin_page() -> rx.Component:
    return rx.cond(
        AuthState.is_authenticated & (AuthState.current_role == "admin"),
        admin_view(),
        rx.center(rx.spinner(size="3"), height="100vh"),
    )


def shop_page() -> rx.Component:
    return rx.cond(
        AuthState.is_authenticated,
        user_shop_view(),
        rx.center(rx.spinner(size="3"), height="100vh"),
    )


app = rx.App(
    theme=rx.theme(
        appearance="light",
        accent_color="jade",
        gray_color="slate",
        radius="large",
    )
)

app.add_page(index_page, route="/", on_load=AuthState.require_user)
app.add_page(login_page, route="/login", on_load=AuthState.check_login_redirect)
app.add_page(
    admin_page,
    route="/admin",
    on_load=[
        AuthState.require_admin,
        InventoryState.load_all_data,
        InventoryState.start_realtime_sync,
    ],
)
app.add_page(
    shop_page,
    route="/shop",
    on_load=[
        AuthState.require_user,
        InventoryState.load_all_data,
        InventoryState.start_realtime_sync,
    ],
)
