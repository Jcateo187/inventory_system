from datetime import datetime
import reflex as rx
from sqlmodel import Field


class User(rx.Model, table=True):
    """Database model for users, roles, and active session tokens."""

    username: str = Field(unique=True, index=True)
    password_hash: str
    role: str = Field(default="user")  # "admin" or "user"
    session_token: str = Field(default="")


class Product(rx.Model, table=True):
    """Database model for inventory items and stock thresholds."""

    name: str
    category: str = Field(default="General")
    description: str = Field(default="")
    price: float = Field(default=0.0)
    stock: int = Field(default=0)
    low_stock_threshold: int = Field(default=5)
    over_stock_threshold: int = Field(default=50)
    is_archived: bool = Field(default=False)


class Order(rx.Model, table=True):
    """Database model for customer checkout logs."""

    username: str
    items_summary: str
    total_amount: float
    status: str = Field(default="Completed")
    created_at: str = Field(
        default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )