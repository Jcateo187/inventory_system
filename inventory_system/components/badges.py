"""Dynamic Stock Health, Order Status, and Category Badges (Dribbble Pill UI Style)."""

import reflex as rx

from inventory_system.models import InventoryItem, OrderRecord


def stock_status_badge(item: InventoryItem) -> rx.Component:
    """Render pill-shaped status badge in Dribbble's refined pastel-and-ink palette."""
    return rx.match(
        item["stock_tag"],
        (
            "Out of Stock",
            rx.badge(
                rx.hstack(
                    rx.icon("circle-x", size=12),
                    rx.text("Out of Stock"),
                    spacing="1",
                    align="center",
                ),
                color_scheme="crimson",
                variant="solid",
                radius="full",
                size="1",
            ),
        ),
        (
            "Low Stock",
            rx.badge(
                rx.hstack(
                    rx.icon("triangle-alert", size=12),
                    rx.text("Low Stock"),
                    spacing="1",
                    align="center",
                ),
                color_scheme="amber",
                variant="soft",
                radius="full",
                size="1",
            ),
        ),
        (
            "Over-Stock",
            rx.badge(
                rx.hstack(
                    rx.icon("layers", size=12),
                    rx.text("Over-Stock"),
                    spacing="1",
                    align="center",
                ),
                color_scheme="iris",
                variant="soft",
                radius="full",
                size="1",
            ),
        ),
        rx.badge(
            rx.hstack(
                rx.icon("circle-check", size=12),
                rx.text("Optimal Stock"),
                spacing="1",
                align="center",
            ),
            color_scheme="jade",
            variant="soft",
            radius="full",
            size="1",
        ),
    )


def item_active_badge(item: InventoryItem) -> rx.Component:
    """Render Active, Archived, or Trashed visibility pill."""
    return rx.cond(
        item["is_trashed"],
        rx.badge("Trashed", color_scheme="crimson", variant="soft", radius="full", size="1"),
        rx.cond(
            item["is_active"],
            rx.badge("Active", color_scheme="jade", variant="soft", radius="full", size="1"),
            rx.badge("Archived", color_scheme="gray", variant="soft", radius="full", size="1"),
        ),
    )


def category_badge(category: rx.Var[str] | str) -> rx.Component:
    """Render soft pearl Dribbble category tag."""
    return rx.box(
        rx.text(
            category,
            size="1",
            weight="medium",
            color="#3D3D4E",
        ),
        padding_x="10px",
        padding_y="3px",
        border_radius="999px",
        background="#F3F3F6",
        display="inline-block",
    )


def order_status_badge(order: OrderRecord) -> rx.Component:
    """Render color-coded Purchase Order fulfillment status pill."""
    return rx.match(
        order["status"],
        (
            "Pending",
            rx.badge(
                rx.hstack(rx.icon("clock", size=12), rx.text("Pending"), spacing="1", align="center"),
                color_scheme="amber",
                variant="soft",
                radius="full",
                size="2",
            ),
        ),
        (
            "Processing",
            rx.badge(
                rx.hstack(rx.icon("loader", size=12), rx.text("Processing"), spacing="1", align="center"),
                color_scheme="iris",
                variant="soft",
                radius="full",
                size="2",
            ),
        ),
        (
            "Completed",
            rx.badge(
                rx.hstack(rx.icon("check-check", size=12), rx.text("Completed"), spacing="1", align="center"),
                color_scheme="jade",
                variant="soft",
                radius="full",
                size="2",
            ),
        ),
        (
            "Cancelled",
            rx.badge(
                rx.hstack(rx.icon("ban", size=12), rx.text("Cancelled"), spacing="1", align="center"),
                color_scheme="crimson",
                variant="soft",
                radius="full",
                size="2",
            ),
        ),
        rx.badge(order["status"], color_scheme="gray", variant="soft", radius="full", size="2"),
    )
