"""Main Reflex Application Entry Point & Route Configuration for ReflexStock (Dribbble UI Aesthetic)."""

import reflex as rx

from inventory_system.pages.admin_dashboard import admin_dashboard_page
from inventory_system.pages.login import admin_signup_page, login_page
from inventory_system.pages.user_shop import user_shop_page
from inventory_system.services.security import SecurityAndRateLimitMiddleware
from inventory_system.state.analytics_state import AnalyticsState
from inventory_system.state.auth_state import AuthState
from inventory_system.state.cart_state import CartState
from inventory_system.state.inventory_state import InventoryState

app = rx.App(
    api_transformer=SecurityAndRateLimitMiddleware,
    stylesheets=[
        "https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Source+Serif+4:ital,opsz,wght@0,8..60,600..800;1,8..60,600..800&family=IBM+Plex+Mono:wght@500;600&display=swap"
    ],
    style={
        "font_family": "'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif",
        "background_color": "#FFFFFF",
        "color": "#0D0C22",
        "overflow_x": "hidden",
    },
)

app.add_page(
    login_page,
    route="/",
    title="ReflexStock — Sign In",
    on_load=AuthState.guard_login_page,
)
app.add_page(
    login_page,
    route="/login",
    title="ReflexStock — Sign In",
    on_load=AuthState.guard_login_page,
)
app.add_page(
    admin_signup_page,
    route="/admin-signup",
    title="ReflexStock — Admin Sign Up",
    on_load=AuthState.reset_admin_signup_gate,
)

app.add_page(
    admin_dashboard_page,
    route="/admin",
    title="ReflexStock — Warehouse & Ledger Studio",
    on_load=[
        AuthState.guard_admin_route,
        InventoryState.load_inventory_and_orders,
        AnalyticsState.seed_initial_telemetry,
    ],
)

app.add_page(
    user_shop_page,
    route="/shop",
    title="ReflexStock — Discover Wholesale Supplies",
    on_load=[
        AuthState.guard_user_route,
        CartState.load_shop_session,
    ],
)
