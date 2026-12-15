"""Reusable Dribbble-Style Skeleton Loading Placeholders (Frameless Shot Cards, Pill KPIs & Tables)."""

import reflex as rx


def kpi_tile_skeleton() -> rx.Component:
    return rx.box(
        rx.hstack(
            rx.vstack(
                rx.skeleton(width="82px", height="12px", loading=True),
                rx.skeleton(width="116px", height="26px", loading=True),
                rx.skeleton(width="136px", height="12px", loading=True),
                spacing="2",
                align="start",
            ),
            rx.spacer(),
            rx.skeleton(width="42px", height="42px", loading=True, style={"borderRadius": "999px"}),
            width="100%",
            align="center",
        ),
        padding="18px 20px",
        border_radius="16px",
        background="#FFFFFF",
        border="1px solid #E7E7E9",
    )


def kpi_grid_skeleton() -> rx.Component:
    return rx.grid(
        kpi_tile_skeleton(),
        kpi_tile_skeleton(),
        kpi_tile_skeleton(),
        kpi_tile_skeleton(),
        columns=rx.breakpoints(initial="1", sm="2", lg="4"),
        spacing="4",
        width="100%",
    )


def product_card_skeleton() -> rx.Component:
    """Frameless Dribbble shot-card skeleton (4:3 rounded thumbnail + clean metadata row below)."""
    return rx.vstack(
        rx.skeleton(
            width="100%",
            height="210px",
            loading=True,
            style={"borderRadius": "12px"},
        ),
        rx.hstack(
            rx.hstack(
                rx.skeleton(width="24px", height="24px", loading=True, style={"borderRadius": "999px"}),
                rx.skeleton(width="124px", height="14px", loading=True),
                spacing="2",
                align="center",
            ),
            rx.spacer(),
            rx.skeleton(width="62px", height="14px", loading=True),
            width="100%",
            align="center",
        ),
        spacing="2",
        width="100%",
    )


def product_grid_skeleton(count: int = 8) -> rx.Component:
    return rx.grid(
        *[product_card_skeleton() for _ in range(count)],
        columns=rx.breakpoints(initial="1", sm="2", lg="3", xl="4"),
        spacing="5",
        width="100%",
    )


def order_card_skeleton() -> rx.Component:
    return rx.box(
        rx.flex(
            rx.vstack(
                rx.hstack(
                    rx.skeleton(width="116px", height="18px", loading=True),
                    rx.skeleton(
                        width="78px",
                        height="20px",
                        loading=True,
                        style={"borderRadius": "999px"},
                    ),
                    rx.skeleton(width="126px", height="16px", loading=True),
                    spacing="2",
                    align="center",
                    wrap="wrap",
                ),
                rx.skeleton(width="82%", height="15px", loading=True),
                rx.skeleton(width="58%", height="13px", loading=True),
                spacing="2",
                align="start",
                flex="1",
                min_width="0",
            ),
            rx.vstack(
                rx.skeleton(width="56px", height="12px", loading=True),
                rx.skeleton(width="94px", height="22px", loading=True),
                rx.skeleton(width="88px", height="28px", loading=True, style={"borderRadius": "999px"}),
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
        width="100%",
    )


def orders_feed_skeleton(count: int = 3) -> rx.Component:
    return rx.vstack(
        *[order_card_skeleton() for _ in range(count)],
        spacing="3",
        width="100%",
    )


def _inventory_row_skeleton() -> rx.Component:
    return rx.table.row(
        rx.table.cell(
            rx.hstack(
                rx.skeleton(
                    width="44px",
                    height="44px",
                    loading=True,
                    style={"borderRadius": "10px"},
                ),
                rx.vstack(
                    rx.skeleton(width="136px", height="14px", loading=True),
                    rx.skeleton(width="78px", height="11px", loading=True),
                    spacing="1",
                ),
                spacing="3",
                align="center",
            )
        ),
        rx.table.cell(rx.skeleton(width="84px", height="22px", loading=True, style={"borderRadius": "999px"})),
        rx.table.cell(rx.skeleton(width="78px", height="15px", loading=True)),
        rx.table.cell(
            rx.vstack(
                rx.skeleton(width="124px", height="24px", loading=True),
                rx.skeleton(width="96px", height="11px", loading=True),
                spacing="1",
            )
        ),
        rx.table.cell(
            rx.skeleton(width="94px", height="22px", loading=True, style={"borderRadius": "999px"})
        ),
        rx.table.cell(
            rx.hstack(
                rx.skeleton(width="58px", height="26px", loading=True, style={"borderRadius": "999px"}),
                rx.skeleton(width="54px", height="26px", loading=True, style={"borderRadius": "999px"}),
                spacing="2",
            )
        ),
        align="center",
    )


def inventory_table_skeleton(rows: int = 6) -> rx.Component:
    return rx.box(
        rx.table.root(
            rx.table.header(
                rx.table.row(
                    rx.table.column_header_cell("Item & SKU"),
                    rx.table.column_header_cell("Bin & Supplier"),
                    rx.table.column_header_cell("Price"),
                    rx.table.column_header_cell("Stock"),
                    rx.table.column_header_cell("Health"),
                    rx.table.column_header_cell("Actions"),
                ),
                style={"background": "#F8F7F4"},
            ),
            rx.table.body(*[_inventory_row_skeleton() for _ in range(rows)]),
            width="100%",
            min_width="760px",
        ),
        width="100%",
        overflow_x="auto",
    )


def _admin_order_row_skeleton() -> rx.Component:
    return rx.table.row(
        rx.table.cell(
            rx.vstack(
                rx.skeleton(width="96px", height="15px", loading=True),
                rx.skeleton(width="112px", height="11px", loading=True),
                spacing="1",
            )
        ),
        rx.table.cell(
            rx.vstack(
                rx.skeleton(width="110px", height="14px", loading=True),
                rx.skeleton(width="140px", height="11px", loading=True),
                spacing="1",
            )
        ),
        rx.table.cell(
            rx.vstack(
                rx.skeleton(width="180px", height="14px", loading=True),
                rx.skeleton(width="110px", height="18px", loading=True),
                spacing="1",
            )
        ),
        rx.table.cell(rx.skeleton(width="80px", height="16px", loading=True)),
        rx.table.cell(
            rx.skeleton(width="82px", height="22px", loading=True, style={"borderRadius": "999px"})
        ),
        rx.table.cell(
            rx.hstack(
                rx.skeleton(width="68px", height="24px", loading=True, style={"borderRadius": "999px"}),
                rx.skeleton(width="26px", height="24px", loading=True, style={"borderRadius": "999px"}),
                spacing="2",
            )
        ),
        align="center",
    )


def admin_orders_table_skeleton(rows: int = 5) -> rx.Component:
    return rx.box(
        rx.table.root(
            rx.table.header(
                rx.table.row(
                    rx.table.column_header_cell("PO Number"),
                    rx.table.column_header_cell("Buyer"),
                    rx.table.column_header_cell("Items & Terms"),
                    rx.table.column_header_cell("Total"),
                    rx.table.column_header_cell("Status"),
                    rx.table.column_header_cell("Actions"),
                ),
                style={"background": "#F8F7F4"},
            ),
            rx.table.body(*[_admin_order_row_skeleton() for _ in range(rows)]),
            width="100%",
            min_width="820px",
        ),
        width="100%",
        overflow_x="auto",
    )


def cart_item_skeleton() -> rx.Component:
    return rx.box(
        rx.hstack(
            rx.skeleton(
                width="48px",
                height="48px",
                loading=True,
                style={"borderRadius": "10px", "flexShrink": "0"},
            ),
            rx.vstack(
                rx.hstack(
                    rx.skeleton(width="132px", height="14px", loading=True),
                    rx.spacer(),
                    rx.skeleton(width="16px", height="16px", loading=True),
                    width="100%",
                    align="center",
                ),
                rx.hstack(
                    rx.skeleton(width="68px", height="15px", loading=True),
                    rx.spacer(),
                    rx.hstack(
                        rx.skeleton(width="22px", height="22px", loading=True),
                        rx.skeleton(width="20px", height="16px", loading=True),
                        rx.skeleton(width="22px", height="22px", loading=True),
                        spacing="1",
                        align="center",
                    ),
                    width="100%",
                    align="center",
                ),
                spacing="2",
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


def cart_panel_skeleton(count: int = 3) -> rx.Component:
    return rx.vstack(
        *[cart_item_skeleton() for _ in range(count)],
        spacing="2",
        width="100%",
    )


def _active_cart_row_skeleton() -> rx.Component:
    return rx.table.row(
        rx.table.cell(
            rx.vstack(
                rx.skeleton(width="115px", height="14px", loading=True),
                rx.skeleton(width="150px", height="11px", loading=True),
                spacing="1",
            )
        ),
        rx.table.cell(rx.skeleton(width="210px", height="15px", loading=True)),
        rx.table.cell(rx.skeleton(width="58px", height="16px", loading=True)),
        rx.table.cell(rx.skeleton(width="76px", height="16px", loading=True)),
        rx.table.cell(
            rx.skeleton(width="94px", height="20px", loading=True, style={"borderRadius": "999px"})
        ),
        rx.table.cell(rx.skeleton(width="106px", height="12px", loading=True)),
        align="center",
    )


def active_carts_table_skeleton(rows: int = 4) -> rx.Component:
    return rx.box(
        rx.table.root(
            rx.table.header(
                rx.table.row(
                    rx.table.column_header_cell("Buyer"),
                    rx.table.column_header_cell("Draft Line Items"),
                    rx.table.column_header_cell("Units"),
                    rx.table.column_header_cell("Est. Value"),
                    rx.table.column_header_cell("Stage"),
                    rx.table.column_header_cell("Updated"),
                ),
                style={"background": "#F8F7F4"},
            ),
            rx.table.body(*[_active_cart_row_skeleton() for _ in range(rows)]),
            width="100%",
            min_width="780px",
        ),
        width="100%",
        overflow_x="auto",
    )
