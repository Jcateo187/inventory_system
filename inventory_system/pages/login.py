"""ReflexStock Dribbble-Style Split-Sidebar Login & PIN-Protected Admin Sign-Up Pages."""

import reflex as rx

from inventory_system.components.navbar import reflexstock_brand_logo
from inventory_system.state.auth_state import AuthState


_DRIBBBLE_INPUT_STYLE = {
    "background": "#FFFFFF",
    "borderRadius": "12px",
    "height": "46px",
    "border": "1.5px solid #E7E7E9",
    "fontSize": "14px",
}


def _login_form() -> rx.Component:
    return rx.form(
        rx.vstack(
            rx.vstack(
                rx.text(
                    "Username or Work Email",
                    size="2",
                    weight="bold",
                    color="#0D0C22",
                ),
                rx.input(
                    name="login_identifier",
                    placeholder="Enter your username or work email",
                    value=AuthState.login_identifier,
                    on_change=AuthState.set_login_identifier,
                    size="3",
                    width="100%",
                    style=_DRIBBBLE_INPUT_STYLE,
                ),
                spacing="2",
                width="100%",
            ),
            rx.vstack(
                rx.hstack(
                    rx.text(
                        "Password",
                        size="2",
                        weight="bold",
                        color="#0D0C22",
                    ),
                    rx.spacer(),
                    rx.text(
                        "Buyer & Ops Access",
                        size="1",
                        color="#9E9EA7",
                    ),
                    width="100%",
                    align="center",
                ),
                rx.input(
                    rx.input.slot(
                        rx.icon_button(
                            rx.icon(rx.cond(AuthState.show_login_password, "eye-off", "eye"), size=16),
                            type="button",
                            size="1",
                            radius="full",
                            variant="ghost",
                            color_scheme="gray",
                            on_click=AuthState.toggle_login_password,
                            cursor="pointer",
                        ),
                        side="right",
                    ),
                    name="login_password",
                    type=rx.cond(AuthState.show_login_password, "text", "password"),
                    placeholder="Enter password",
                    value=AuthState.login_password,
                    on_change=AuthState.set_login_password,
                    size="3",
                    width="100%",
                    style=_DRIBBBLE_INPUT_STYLE,
                ),
                spacing="2",
                width="100%",
            ),
            rx.button(
                "Sign In",
                rx.icon("arrow-right", size=16),
                type="submit",
                size="3",
                radius="full",
                width="100%",
                style={
                    "background": "#0D0C22",
                    "color": "#FFFFFF",
                    "fontWeight": "bold",
                    "height": "48px",
                    "cursor": "pointer",
                    "marginTop": "4px",
                },
                loading=AuthState.is_submitting,
            ),
            spacing="4",
            width="100%",
        ),
        on_submit=AuthState.handle_login,
        width="100%",
    )


def _register_form() -> rx.Component:
    return rx.form(
        rx.vstack(
            rx.vstack(
                rx.hstack(
                    rx.text("Buyer Username *", size="2", weight="bold", color="#0D0C22"),
                    rx.spacer(),
                    rx.text("3–20 alphanumeric/_", size="1", color="#9E9EA7"),
                    width="100%",
                    align="center",
                    wrap="wrap",
                    spacing="1",
                ),
                rx.input(
                    name="reg_username",
                    placeholder="e.g. juan_delacruz",
                    value=AuthState.reg_username,
                    on_change=AuthState.set_reg_username,
                    size="3",
                    width="100%",
                    style=_DRIBBBLE_INPUT_STYLE,
                ),
                spacing="1",
                width="100%",
            ),
            rx.vstack(
                rx.hstack(
                    rx.text("Full Name *", size="2", weight="bold", color="#0D0C22"),
                    rx.spacer(),
                    rx.text("Letters & spaces", size="1", color="#9E9EA7"),
                    width="100%",
                    align="center",
                    wrap="wrap",
                    spacing="1",
                ),
                rx.input(
                    name="reg_full_name",
                    placeholder="e.g. Juan Dela Cruz",
                    value=AuthState.reg_full_name,
                    on_change=AuthState.set_reg_full_name,
                    size="3",
                    width="100%",
                    style=_DRIBBBLE_INPUT_STYLE,
                ),
                spacing="1",
                width="100%",
            ),
            rx.vstack(
                rx.hstack(
                    rx.text("Work Email *", size="2", weight="bold", color="#0D0C22"),
                    rx.spacer(),
                    rx.text("Valid company email", size="1", color="#9E9EA7"),
                    width="100%",
                    align="center",
                    wrap="wrap",
                    spacing="1",
                ),
                rx.input(
                    name="reg_email",
                    type="email",
                    placeholder="buyer@company.com",
                    value=AuthState.reg_email,
                    on_change=AuthState.set_reg_email,
                    size="3",
                    width="100%",
                    style=_DRIBBBLE_INPUT_STYLE,
                ),
                spacing="1",
                width="100%",
            ),
            rx.vstack(
                rx.hstack(
                    rx.text("Password *", size="2", weight="bold", color="#0D0C22"),
                    rx.spacer(),
                    rx.text("Min 6 chars (letters + digits)", size="1", color="#9E9EA7"),
                    width="100%",
                    align="center",
                    wrap="wrap",
                    spacing="1",
                ),
                rx.input(
                    rx.input.slot(
                        rx.icon_button(
                            rx.icon(rx.cond(AuthState.show_reg_password, "eye-off", "eye"), size=15),
                            type="button",
                            size="1",
                            radius="full",
                            variant="ghost",
                            color_scheme="gray",
                            on_click=AuthState.toggle_reg_password,
                            cursor="pointer",
                        ),
                        side="right",
                    ),
                    name="reg_password",
                    type=rx.cond(AuthState.show_reg_password, "text", "password"),
                    placeholder="Min 6 chars with letters & numbers",
                    value=AuthState.reg_password,
                    on_change=AuthState.set_reg_password,
                    size="3",
                    width="100%",
                    style=_DRIBBBLE_INPUT_STYLE,
                ),
                spacing="1",
                width="100%",
            ),
            rx.button(
                "Create Buyer Account",
                rx.icon("arrow-right", size=16),
                type="submit",
                size="3",
                radius="full",
                width="100%",
                style={
                    "background": "#EA4C89",
                    "color": "#FFFFFF",
                    "fontWeight": "bold",
                    "height": "48px",
                    "cursor": "pointer",
                    "marginTop": "4px",
                },
                loading=AuthState.is_submitting,
            ),
            spacing="3",
            width="100%",
        ),
        on_submit=AuthState.handle_register,
        width="100%",
    )


def _auth_pill_tab(label: str, tab_key: str) -> rx.Component:
    active = AuthState.auth_tab == tab_key
    return rx.box(
        rx.text(
            label,
            size="2",
            weight=rx.cond(active, "bold", "medium"),
            color=rx.cond(active, "#0D0C22", "#6E6D7A"),
        ),
        padding_y="9px",
        padding_x="14px",
        border_radius="999px",
        background=rx.cond(active, "#FFFFFF", "transparent"),
        box_shadow=rx.cond(active, "0 2px 8px rgba(13, 12, 34, 0.08)", "none"),
        cursor="pointer",
        on_click=AuthState.set_auth_tab(tab_key),
        text_align="center",
        transition="all 0.15s ease",
    )


def _zone_pill_item(zone: str, label: str, bins: str, dot_color: str) -> rx.Component:
    return rx.hstack(
        rx.box(
            width="8px",
            height="8px",
            border_radius="999px",
            background=dot_color,
            flex_shrink="0",
        ),
        rx.text(
            zone,
            font_size="11px",
            weight="bold",
            color="rgba(255,255,255,0.72)",
            style={"fontFamily": "'IBM Plex Mono', monospace"},
        ),
        rx.text(label, size="2", weight="medium", color="#FFFFFF"),
        rx.spacer(),
        rx.text(
            bins,
            font_size="11px",
            color="rgba(255,255,255,0.75)",
            style={"fontFamily": "'IBM Plex Mono', monospace"},
        ),
        width="100%",
        align="center",
        spacing="2",
        padding_x="12px",
        padding_y="8px",
        border_radius="12px",
        background="rgba(255, 255, 255, 0.08)",
        border="1px solid rgba(255, 255, 255, 0.12)",
    )


def _dribbble_art_sidebar() -> rx.Component:
    """Dribbble's signature narrow artistic left sidebar with ReflexStock B2B bay highlights."""
    return rx.flex(
        rx.hstack(
            reflexstock_brand_logo(size="6", show_store_badge=True, inverted=True),
            rx.spacer(),
            rx.box(
                rx.text(
                    "B2B LIVE",
                    font_size="10px",
                    weight="bold",
                    color="#FFFFFF",
                    style={"fontFamily": "'IBM Plex Mono', monospace", "letterSpacing": "0.08em"},
                ),
                padding_x="9px",
                padding_y="3px",
                border_radius="999px",
                background="rgba(234, 76, 137, 0.3)",
                border="1px solid rgba(240, 130, 172, 0.45)",
            ),
            width="100%",
            align="center",
        ),
        rx.vstack(
            rx.text(
                "WHOLESALE PROCUREMENT STUDIO",
                font_size="11px",
                weight="bold",
                color="#F9A8D4",
                style={"fontFamily": "'IBM Plex Mono', monospace", "letterSpacing": "0.1em"},
            ),
            rx.heading(
                "Discover & source curated warehouse supplies.",
                size=rx.breakpoints(initial="6", lg="7"),
                weight="bold",
                color="#FFFFFF",
                line_height="1.15",
                style={"fontFamily": "'Source Serif 4', Georgia, serif"},
            ),
            rx.text(
                "Browse live warehouse bins, draft multi-term Purchase Orders, and audit every stock movement in real time.",
                size="2",
                color="rgba(255, 255, 255, 0.78)",
                line_height="1.6",
            ),
            spacing="3",
            align="start",
            width="100%",
            padding_y=rx.breakpoints(initial="12px", lg="20px"),
        ),
        rx.vstack(
            rx.hstack(
                rx.text(
                    "ACTIVE DISTRIBUTION BAYS",
                    font_size="10px",
                    weight="bold",
                    color="rgba(255, 255, 255, 0.65)",
                    style={"fontFamily": "'IBM Plex Mono', monospace", "letterSpacing": "0.08em"},
                ),
                rx.spacer(),
                rx.text(
                    "12 SKUs",
                    font_size="10px",
                    weight="bold",
                    color="#F9A8D4",
                    style={"fontFamily": "'IBM Plex Mono', monospace"},
                ),
                width="100%",
                align="center",
            ),
            _zone_pill_item("A", "Ergonomics", "A1-01 – A2-02", "#EA4C89"),
            _zone_pill_item("B", "Lighting", "B1-01 – B1-05", "#F59E0B"),
            _zone_pill_item("C", "Stationery", "C1-01 – C2-02", "#38BDF8"),
            _zone_pill_item("D", "Organization", "D1-01 – D1-04", "#A78BFA"),
            _zone_pill_item("E", "Breakroom", "E1-01 – E1-03", "#34D399"),
            spacing="2",
            width="100%",
            display=rx.breakpoints(initial="none", lg="flex"),
        ),
        rx.hstack(
            rx.hstack(
                rx.box(width="7px", height="7px", border_radius="999px", background="#34D399"),
                rx.text(
                    "Live Cloud Database Sync Active",
                    size="1",
                    color="rgba(255, 255, 255, 0.8)",
                ),
                spacing="2",
                align="center",
            ),
            rx.spacer(),
            rx.text(
                "NET-30 • WIRE • COD",
                font_size="10px",
                color="rgba(255, 255, 255, 0.62)",
                style={"fontFamily": "'IBM Plex Mono', monospace"},
            ),
            width="100%",
            align="center",
            padding_top="14px",
            border_top="1px solid rgba(255, 255, 255, 0.14)",
            display=rx.breakpoints(initial="none", lg="flex"),
        ),
        direction="column",
        justify="between",
        width=rx.breakpoints(initial="100%", lg="420px", xl="460px"),
        min_width=rx.breakpoints(initial="0", lg="420px", xl="460px"),
        min_height=rx.breakpoints(initial="auto", lg="100dvh"),
        padding=rx.breakpoints(initial="24px 22px", sm="32px", lg="40px 36px"),
        style={
            "background": "radial-gradient(circle at 85% 15%, rgba(234, 76, 137, 0.42) 0%, transparent 48%), linear-gradient(160deg, #0D0C22 0%, #1F1638 52%, #3D1840 100%)",
        },
        flex_shrink="0",
    )


def _dribbble_auth_canvas() -> rx.Component:
    """Open pure-white Dribbble right-hand auth canvas."""
    return rx.flex(
        rx.hstack(
            rx.spacer(),
            rx.hstack(
                rx.text(
                    rx.cond(
                        AuthState.auth_tab == "login",
                        "New procurement buyer?",
                        "Already have an account?",
                    ),
                    size="2",
                    color="#6E6D7A",
                ),
                rx.cond(
                    AuthState.auth_tab == "login",
                    rx.text(
                        "Sign up",
                        size="2",
                        weight="bold",
                        color="#EA4C89",
                        cursor="pointer",
                        on_click=AuthState.set_auth_tab("register"),
                    ),
                    rx.text(
                        "Sign in",
                        size="2",
                        weight="bold",
                        color="#EA4C89",
                        cursor="pointer",
                        on_click=AuthState.set_auth_tab("login"),
                    ),
                ),
                spacing="2",
                align="center",
            ),
            width="100%",
            padding_bottom="16px",
        ),
        rx.center(
            rx.vstack(
                rx.vstack(
                    rx.heading(
                        rx.cond(
                            AuthState.auth_tab == "login",
                            "Sign in to ReflexStock",
                            "Create a buyer account",
                        ),
                        size=rx.breakpoints(initial="6", sm="7"),
                        weight="bold",
                        color="#0D0C22",
                        style={"fontFamily": "'Source Serif 4', Georgia, serif", "letterSpacing": "-0.02em"},
                    ),
                    rx.text(
                        rx.cond(
                            AuthState.auth_tab == "login",
                            "Access live warehouse stock, wholesale PO drafts, and fulfillment tracking.",
                            "Register your buyer workspace to issue Net-30, Bank Transfer, or COD Purchase Orders.",
                        ),
                        size="2",
                        color="#6E6D7A",
                        line_height="1.55",
                    ),
                    spacing="2",
                    align="start",
                    width="100%",
                ),
                rx.box(
                    rx.grid(
                        _auth_pill_tab("Sign In", "login"),
                        _auth_pill_tab("Register Buyer", "register"),
                        columns="2",
                        spacing="1",
                        width="100%",
                    ),
                    padding="4px",
                    border_radius="999px",
                    background="#F8F7F4",
                    border="1px solid #E7E7E9",
                    width="100%",
                ),
                rx.cond(
                    AuthState.auth_error != "",
                    rx.callout(
                        AuthState.auth_error,
                        icon="triangle-alert",
                        color_scheme="crimson",
                        size="1",
                        width="100%",
                    ),
                    rx.fragment(),
                ),
                rx.cond(
                    AuthState.auth_tab == "login",
                    _login_form(),
                    _register_form(),
                ),
                rx.divider(border_color="#F3F3F6", margin_y="4px"),
                rx.hstack(
                    rx.link(
                        rx.hstack(
                            rx.center(
                                rx.icon("key-round", size=14, color="#EA4C89"),
                                width="28px",
                                height="28px",
                                border_radius="999px",
                                background="#FDF2F8",
                            ),
                            rx.vstack(
                                rx.text("Warehouse Admin Sign-Up", size="2", weight="bold", color="#0D0C22"),
                                rx.text("Requires ops security PIN", size="1", color="#6E6D7A"),
                                spacing="0",
                                align="start",
                            ),
                            spacing="2",
                            align="center",
                        ),
                        href="/admin-signup",
                        underline="none",
                    ),
                    rx.spacer(),
                    rx.link(
                        rx.icon("chevron-right", size=16, color="#6E6D7A"),
                        href="/admin-signup",
                        underline="none",
                    ),
                    width="100%",
                    align="center",
                    padding="12px 14px",
                    border_radius="14px",
                    background="#F8F7F4",
                    border="1px solid #E7E7E9",
                    _hover={"border_color": "#0D0C22"},
                ),
                spacing="4",
                width="100%",
                max_width="416px",
            ),
            flex="1",
            width="100%",
            padding_y="16px",
        ),
        direction="column",
        flex="1",
        width="100%",
        min_height=rx.breakpoints(initial="auto", lg="100dvh"),
        padding=rx.breakpoints(initial="24px 20px", sm="32px 40px", lg="32px 56px"),
        background="#FFFFFF",
    )


def login_page() -> rx.Component:
    return rx.flex(
        _dribbble_art_sidebar(),
        _dribbble_auth_canvas(),
        direction=rx.breakpoints(initial="column", lg="row"),
        width="100%",
        max_width="100vw",
        min_height="100dvh",
        overflow_x="hidden",
        background="#FFFFFF",
    )


def _admin_pin_gate_card() -> rx.Component:
    return rx.form(
        rx.vstack(
            rx.hstack(
                rx.center(
                    rx.icon("key-round", size=22, color="#EA4C89"),
                    width="48px",
                    height="48px",
                    border_radius="14px",
                    background="#FDF2F8",
                ),
                rx.vstack(
                    rx.text(
                        "SECURITY VERIFICATION",
                        font_size="10px",
                        weight="bold",
                        color="#EA4C89",
                        style={"fontFamily": "'IBM Plex Mono', monospace", "letterSpacing": "0.08em"},
                    ),
                    rx.heading(
                        "Enter Warehouse Admin PIN",
                        size="5",
                        weight="bold",
                        color="#0D0C22",
                        style={"fontFamily": "'Source Serif 4', Georgia, serif"},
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
                AuthState.admin_pin_error != "",
                rx.callout(
                    AuthState.admin_pin_error,
                    icon="triangle-alert",
                    color_scheme="crimson",
                    size="1",
                    width="100%",
                ),
                rx.fragment(),
            ),
            rx.input(
                name="admin_pin_input",
                type="password",
                placeholder="Enter security PIN",
                value=AuthState.admin_pin_input,
                on_change=AuthState.set_admin_pin_input,
                size="3",
                width="100%",
                text_align="center",
                style={
                    **_DRIBBBLE_INPUT_STYLE,
                    "background": "#F8F7F4",
                    "fontFamily": "'IBM Plex Mono', monospace",
                    "letterSpacing": "0.18em",
                },
            ),
            rx.button(
                "Unlock Admin Registration",
                type="submit",
                size="3",
                radius="full",
                width="100%",
                style={
                    "background": "#0D0C22",
                    "color": "#FFFFFF",
                    "fontWeight": "bold",
                    "height": "46px",
                    "cursor": "pointer",
                },
            ),
            rx.center(
                rx.link(
                    rx.text("← Back to Portal Sign In", size="2", weight="medium", color="#6E6D7A"),
                    href="/login",
                    underline="none",
                ),
                width="100%",
                padding_top="4px",
            ),
            spacing="4",
            width="100%",
        ),
        on_submit=AuthState.verify_admin_pin,
        width="100%",
    )


def _admin_create_signup_form() -> rx.Component:
    return rx.form(
        rx.vstack(
            rx.hstack(
                reflexstock_brand_logo("5", show_store_badge=False),
                rx.spacer(),
                rx.badge("UNLOCKED", color_scheme="jade", variant="soft", radius="full", size="1"),
                width="100%",
                align="center",
            ),
            rx.heading(
                "Register Warehouse Ops Admin",
                size="6",
                weight="bold",
                color="#0D0C22",
                style={"fontFamily": "'Source Serif 4', Georgia, serif"},
            ),
            rx.divider(border_color="#F3F3F6"),
            rx.cond(
                AuthState.auth_error != "",
                rx.callout(
                    AuthState.auth_error,
                    icon="triangle-alert",
                    color_scheme="crimson",
                    size="1",
                    width="100%",
                ),
                rx.fragment(),
            ),
            rx.vstack(
                rx.hstack(
                    rx.text("Admin Username *", size="2", weight="bold", color="#0D0C22"),
                    rx.spacer(),
                    rx.text("3–20 alphanumeric/_", size="1", color="#9E9EA7"),
                    width="100%",
                    align="center",
                    wrap="wrap",
                    spacing="1",
                ),
                rx.input(
                    name="admin_reg_username",
                    placeholder="e.g. ops_manager",
                    value=AuthState.admin_reg_username,
                    on_change=AuthState.set_admin_reg_username,
                    size="3",
                    width="100%",
                    style=_DRIBBBLE_INPUT_STYLE,
                ),
                spacing="1",
                width="100%",
            ),
            rx.vstack(
                rx.hstack(
                    rx.text("Full Name *", size="2", weight="bold", color="#0D0C22"),
                    rx.spacer(),
                    rx.text("Letters & spaces", size="1", color="#9E9EA7"),
                    width="100%",
                    align="center",
                    wrap="wrap",
                    spacing="1",
                ),
                rx.input(
                    name="admin_reg_full_name",
                    placeholder="Warehouse Manager Name",
                    value=AuthState.admin_reg_full_name,
                    on_change=AuthState.set_admin_reg_full_name,
                    size="3",
                    width="100%",
                    style=_DRIBBBLE_INPUT_STYLE,
                ),
                spacing="1",
                width="100%",
            ),
            rx.vstack(
                rx.hstack(
                    rx.text("Work Email *", size="2", weight="bold", color="#0D0C22"),
                    rx.spacer(),
                    rx.text("Valid email", size="1", color="#9E9EA7"),
                    width="100%",
                    align="center",
                    wrap="wrap",
                    spacing="1",
                ),
                rx.input(
                    name="admin_reg_email",
                    type="email",
                    placeholder="ops@company.com",
                    value=AuthState.admin_reg_email,
                    on_change=AuthState.set_admin_reg_email,
                    size="3",
                    width="100%",
                    style=_DRIBBBLE_INPUT_STYLE,
                ),
                spacing="1",
                width="100%",
            ),
            rx.vstack(
                rx.hstack(
                    rx.text("Password *", size="2", weight="bold", color="#0D0C22"),
                    rx.spacer(),
                    rx.text("Min 6 chars (letters + digits)", size="1", color="#9E9EA7"),
                    width="100%",
                    align="center",
                    wrap="wrap",
                    spacing="1",
                ),
                rx.input(
                    rx.input.slot(
                        rx.icon_button(
                            rx.icon(
                                rx.cond(AuthState.show_admin_reg_password, "eye-off", "eye"),
                                size=15,
                            ),
                            type="button",
                            size="1",
                            radius="full",
                            variant="ghost",
                            color_scheme="gray",
                            on_click=AuthState.toggle_admin_reg_password,
                            cursor="pointer",
                        ),
                        side="right",
                    ),
                    name="admin_reg_password",
                    type=rx.cond(AuthState.show_admin_reg_password, "text", "password"),
                    placeholder="Min 6 chars with letters & numbers",
                    value=AuthState.admin_reg_password,
                    on_change=AuthState.set_admin_reg_password,
                    size="3",
                    width="100%",
                    style=_DRIBBBLE_INPUT_STYLE,
                ),
                spacing="1",
                width="100%",
            ),
            rx.button(
                "Create Admin Account",
                type="submit",
                size="3",
                radius="full",
                width="100%",
                style={
                    "background": "#EA4C89",
                    "color": "#FFFFFF",
                    "fontWeight": "bold",
                    "height": "46px",
                    "cursor": "pointer",
                },
                loading=AuthState.is_submitting,
            ),
            rx.center(
                rx.link(
                    rx.text("← Back to Login", size="2", weight="medium", color="#6E6D7A"),
                    href="/login",
                    underline="none",
                ),
                width="100%",
                padding_top="4px",
            ),
            spacing="3",
            width="100%",
        ),
        on_submit=AuthState.handle_admin_register,
        width="100%",
    )


def admin_signup_page() -> rx.Component:
    return rx.center(
        rx.box(
            rx.cond(
                AuthState.admin_pin_unlocked,
                _admin_create_signup_form(),
                _admin_pin_gate_card(),
            ),
            padding=rx.breakpoints(initial="26px 22px", sm="36px"),
            background="#FFFFFF",
            border="1px solid #E7E7E9",
            border_radius="22px",
            box_shadow="0 20px 50px rgba(13, 12, 34, 0.08)",
            width="100%",
            max_width="440px",
        ),
        min_height="100dvh",
        padding=rx.breakpoints(initial="16px", sm="24px"),
        background="#F8F7F4",
    )
