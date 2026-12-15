"""Type-annotated data models for the ReflexStock B2B Wholesale & Warehouse Order System."""

from typing import TypedDict


class UserRecord(TypedDict):
    """Authenticated user profile record."""

    id: str
    username: str
    email: str
    full_name: str
    role: str
    is_active: bool
    delivery_location: str
    payment_method: str
    onboarding_completed: bool
    created_at: str


class SessionRecord(TypedDict):
    """Active session token record."""

    token: str
    user_id: str
    username: str
    full_name: str
    role: str
    expires_at: str
    created_at: str


class InventoryItem(TypedDict):
    """Wholesale inventory SKU record with supplier, warehouse bin, and stock health tagging."""

    id: int
    sku: str
    name: str
    category: str
    supplier_name: str
    warehouse_bin: str
    unit_of_measure: str
    description: str
    image_url: str
    price: float
    price_fmt: str
    original_price_fmt: str
    stock: int
    low_stock_threshold: int
    over_stock_threshold: int
    is_active: bool
    is_trashed: bool
    status_label: str
    stock_tag: str
    stock_color: str
    created_at: str
    updated_at: str


class StockMovementRecord(TypedDict):
    """Audit ledger entry recording every warehouse stock IN/OUT/ADJUST movement."""

    id: int
    item_id: int
    sku: str
    item_name: str
    movement_type: str
    quantity_delta: int
    quantity_delta_fmt: str
    previous_stock: int
    new_stock: int
    reason: str
    reference_code: str
    actor_name: str
    notes: str
    created_at: str
    created_at_fmt: str
    created_at_ago: str


class CartItem(TypedDict):
    """Purchase Order draft line item with live cost calculation."""

    item_id: int
    sku: str
    name: str
    category: str
    warehouse_bin: str
    image_url: str
    unit_price: float
    unit_price_fmt: str
    quantity: int
    max_stock: int
    subtotal: float
    subtotal_fmt: str


class OrderItemRecord(TypedDict):
    """Purchase Order line item."""

    id: int
    order_id: int
    item_id: int
    item_name: str
    sku: str
    unit_price: float
    unit_price_fmt: str
    quantity: int
    subtotal: float
    subtotal_fmt: str


class OrderRecord(TypedDict):
    """B2B Purchase Order record with formatted metadata and settlement terms."""

    id: int
    order_number: str
    user_id: str
    customer_name: str
    customer_email: str
    total_items: int
    total_amount: float
    total_amount_fmt: str
    status: str
    status_color: str
    delivery_location: str
    payment_method: str
    notes: str
    created_at: str
    created_at_fmt: str
    created_at_ago: str
    is_new_order: bool
    is_trashed: bool
    items_summary: str


class ActiveCartSummary(TypedDict):
    """Summary of a buyer's live draft Purchase Order before submission."""

    user_id: str
    username: str
    full_name: str
    email: str
    delivery_location: str
    total_items: int
    total_amount: float
    total_amount_fmt: str
    items_summary: str
    updated_at_fmt: str
