"""Strict Route Security Guards in Dribbble Crisp White, Ink & Rose Aesthetic."""

import reflex as rx

from inventory_system.state.auth_state import AuthState


def _security_gate_fallback() -> rx.Component:
    return rx.center(
        rx.box(
            rx.vstack(
                rx.center(
                    rx.box(
                        rx.icon("lock", size=24, color="#EA4C89"),
                        padding="14px",
                        border_radius="999px",
                        background="#FDF2F8",
                    ),
                    width="100%",
                ),
                rx.heading(
                    "Sign in to continue",
                    size="6",
                    weight="bold",
                    color="#0D0C22",
                    style={"fontFamily": "'Source Serif 4', Georgia, serif"},
                    text_align="center",
                    width="100%",
                ),
                rx.text(
                    "This ReflexStock workspace area requires an authenticated session.",
                    size="2",
                    color="#6E6D7A",
                    text_align="center",
                    width="100%",
                ),
                rx.hstack(
                    rx.link(
                        rx.button(
                            "Sign In",
                            size="3",
                            radius="full",
                            style={
                                "background": "#0D0C22",
                                "color": "#FFFFFF",
                                "fontWeight": "bold",
                                "paddingLeft": "24px",
                                "paddingRight": "24px",
                                "cursor": "pointer",
                            },
                        ),
                        href="/login",
                        underline="none",
                    ),
                    rx.cond(
                        AuthState.is_authenticated,
                        rx.cond(
                            AuthState.is_admin,
                            rx.link(
                                rx.button(
                                    "Warehouse Ops",
                                    size="3",
                                    radius="full",
                                    variant="soft",
                                    color_scheme="crimson",
                                ),
                                href="/admin",
                                underline="none",
                            ),
                            rx.link(
                                rx.button(
                                    "Explore Catalog",
                                    size="3",
                                    radius="full",
                                    variant="soft",
                                    color_scheme="crimson",
                                ),
                                href="/shop",
                                underline="none",
                            ),
                        ),
                        rx.fragment(),
                    ),
                    spacing="3",
                    justify="center",
                    width="100%",
                    padding_top="6px",
                ),
                spacing="3",
                align="center",
                padding="34px 28px",
            ),
            background="#FFFFFF",
            border="1px solid #E7E7E9",
            border_radius="20px",
            box_shadow="0 16px 48px rgba(13, 12, 34, 0.08)",
            max_width="400px",
            width="100%",
        ),
        min_height="100dvh",
        padding="16px",
        background="#F8F7F4",
    )


def _session_loading_screen() -> rx.Component:
    """Airy Dribbble loading indicator while session token is verified."""
    return rx.center(
        rx.vstack(
            rx.box(
                rx.text(
                    "R",
                    size="6",
                    weight="bold",
                    color="#FFFFFF",
                    style={"fontFamily": "'Source Serif 4', Georgia, serif", "fontStyle": "italic"},
                ),
                width="48px",
                height="48px",
                display="flex",
                align_items="center",
                justify_content="center",
                border_radius="999px",
                background="#EA4C89",
                box_shadow="0 8px 24px rgba(234, 76, 137, 0.30)",
            ),
            rx.spinner(size="3", color="#EA4C89"),
            spacing="3",
            align="center",
        ),
        min_height="100dvh",
        width="100%",
        padding="16px",
        background="#FFFFFF",
    )


def admin_route_guard(protected_content: rx.Component) -> rx.Component:
    return rx.cond(
        ~AuthState.auth_resolved | AuthState.is_checking_session,
        _session_loading_screen(),
        rx.cond(
            AuthState.is_authenticated & AuthState.is_admin,
            protected_content,
            _security_gate_fallback(),
        ),
    )


def authenticated_route_guard(protected_content: rx.Component) -> rx.Component:
    return rx.cond(
        ~AuthState.auth_resolved | AuthState.is_checking_session,
        _session_loading_screen(),
        rx.cond(
            AuthState.is_authenticated & AuthState.is_regular_user,
            protected_content,
            _security_gate_fallback(),
        ),
    )
