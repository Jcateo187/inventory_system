import asyncio
import hashlib
import secrets
import pydantic
import reflex as rx
from sqlmodel import SQLModel, select
from .models import Order, Product, User

if not hasattr(rx, "Base"):
    class Base(pydantic.BaseModel):
        pass
    rx.Base = Base


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def ensure_db_seeded() -> None:
    """Ensure SQLite tables/columns exist and seed default accounts and sample inventory."""
    engine = rx.model.get_engine()
    SQLModel.metadata.create_all(engine)

    # Seamlessly migrate product table if new columns were added
    with engine.begin() as conn:
        product_cols = [
            row[1]
            for row in conn.exec_driver_sql("PRAGMA table_info(product)").fetchall()
        ]
        if "description" not in product_cols:
            conn.exec_driver_sql(
                "ALTER TABLE product ADD COLUMN description VARCHAR DEFAULT ''"
            )
        if "is_archived" not in product_cols:
            conn.exec_driver_sql(
                "ALTER TABLE product ADD COLUMN is_archived BOOLEAN DEFAULT 0"
            )

    with rx.session() as session:
        existing_user = session.exec(select(User)).first()
        if not existing_user:
            session.add(
                User(
                    username="admin",
                    password_hash=hash_password("admin123"),
                    role="admin",
                )
            )
            session.add(
                User(
                    username="user",
                    password_hash=hash_password("user123"),
                    role="user",
                )
            )
            session.commit()

        existing_product = session.exec(select(Product)).first()
        if not existing_product:
            sample_products = [
                Product(
                    name="Mechanical Keyboard",
                    category="Electronics",
                    description="Tactile hot-swappable switches with white LED backlight.",
                    price=75.00,
                    stock=18,
                    low_stock_threshold=5,
                    over_stock_threshold=40,
                    is_archived=False,
                ),
                Product(
                    name="Wireless Mouse",
                    category="Electronics",
                    description="Ergonomic 2.4GHz wireless optical mouse with silent clicks.",
                    price=32.50,
                    stock=4,
                    low_stock_threshold=5,
                    over_stock_threshold=40,
                    is_archived=False,
                ),
                Product(
                    name="USB-C Hub Adapter",
                    category="Accessories",
                    description="Multi-port USB-C adapter with HDMI 4K, USB 3.0, and PD charging.",
                    price=24.00,
                    stock=65,
                    low_stock_threshold=10,
                    over_stock_threshold=50,
                    is_archived=False,
                ),
                Product(
                    name="27-Inch IPS Monitor",
                    category="Electronics",
                    description="Ultra-slim 27-inch IPS gaming and productivity monitor.",
                    price=249.99,
                    stock=0,
                    low_stock_threshold=3,
                    over_stock_threshold=20,
                    is_archived=False,
                ),
                Product(
                    name="Ergonomic Desk Mat",
                    category="Office Supplies",
                    description="Waterproof anti-slip extended desk mat for keyboard and mouse.",
                    price=19.00,
                    stock=22,
                    low_stock_threshold=5,
                    over_stock_threshold=45,
                    is_archived=False,
                ),
            ]
            session.add_all(sample_products)
            session.commit()


# Typed DTOs for clean, type-safe rx.foreach rendering
class ProductItem(rx.Base):
    id: int
    name: str
    category: str
    description: str
    price: float
    price_display: str
    stock: int
    low_stock_threshold: int
    over_stock_threshold: int
    stock_status: str
    badge_color: str
    is_archived: bool


class CartItem(rx.Base):
    product_id: int
    name: str
    price: float
    price_display: str
    quantity: int
    max_stock: int
    subtotal: float
    subtotal_display: str


class OrderItem(rx.Base):
    id: int
    username: str
    items_summary: str
    total_display: str
    status: str
    created_at: str


class AuthState(rx.State):
    """Handles login, session tokens, and route guards."""

    session_token: str = rx.LocalStorage("", name="rx_inventory_session_token")
    current_username: str = ""
    current_role: str = ""
    is_authenticated: bool = False

    # Login form fields
    username_input: str = ""
    password_input: str = ""

    def set_username_input(self, value: str) -> None:
        self.username_input = value

    def set_password_input(self, value: str) -> None:
        self.password_input = value

    def _validate_session_from_db(self) -> bool:
        ensure_db_seeded()
        if not self.session_token:
            self.is_authenticated = False
            self.current_username = ""
            self.current_role = ""
            return False

        with rx.session() as session:
            user = session.exec(
                select(User).where(User.session_token == self.session_token)
            ).first()
            if not user:
                self.session_token = ""
                self.is_authenticated = False
                self.current_username = ""
                self.current_role = ""
                return False

            self.is_authenticated = True
            self.current_username = user.username
            self.current_role = user.role
            return True

    def check_login_redirect(self):
        """Route guard for /login: redirect active sessions to their role dashboard."""
        if self._validate_session_from_db():
            return rx.redirect("/admin" if self.current_role == "admin" else "/shop")

    def require_admin(self):
        """Route guard for /admin: enforces valid session token and admin role."""
        if not self._validate_session_from_db():
            return rx.redirect("/login")
        if self.current_role != "admin":
            yield rx.toast.error("Access denied: Administrator privileges required.")
            return rx.redirect("/shop")

    def require_user(self):
        """Route guard for /shop and /: enforces valid authenticated session."""
        if not self._validate_session_from_db():
            return rx.redirect("/login")
        current_path = getattr(self.router.url, "path", "/")
        if current_path in ("/", ""):
            return rx.redirect("/admin" if self.current_role == "admin" else "/shop")

    def handle_login(self):
        ensure_db_seeded()
        username = self.username_input.strip()
        password = self.password_input.strip()

        if not username or not password:
            yield rx.toast.error("Please enter both username and password.")
            return

        with rx.session() as session:
            user = session.exec(
                select(User).where(User.username == username)
            ).first()
            if not user or user.password_hash != hash_password(password):
                yield rx.toast.error("Invalid username or password.")
                return

            token = secrets.token_hex(32)
            user.session_token = token
            session.add(user)
            session.commit()

            self.session_token = token
            self.current_username = user.username
            self.current_role = user.role
            self.is_authenticated = True
            self.password_input = ""

            yield rx.toast.success(f"Welcome back, {user.username} ({user.role})!")
            return rx.redirect("/admin" if user.role == "admin" else "/shop")

    def logout(self):
        if self.session_token:
            with rx.session() as session:
                user = session.exec(
                    select(User).where(User.session_token == self.session_token)
                ).first()
                if user:
                    user.session_token = ""
                    session.add(user)
                    session.commit()

        self.session_token = ""
        self.current_username = ""
        self.current_role = ""
        self.is_authenticated = False
        yield rx.toast.info("Logged out securely.")
        return rx.redirect("/login")


class InventoryState(rx.State):
    """Handles Admin Product CRUD, archiving, dynamic stock tagging, and Order tracking."""

    products: list[ProductItem] = []
    orders: list[OrderItem] = []

    search_query: str = ""
    status_filter: str = "All"
    is_syncing: bool = False

    # Modal & Form state for Add/Edit Product
    modal_open: bool = False
    is_editing: bool = False
    editing_product_id: int = 0
    form_name: str = ""
    form_category: str = "Electronics"
    form_description: str = ""
    form_price: str = ""
    form_stock: str = ""
    form_low_threshold: str = "5"
    form_over_threshold: str = "50"

    # Delete confirmation modal state
    delete_modal_open: bool = False
    delete_target_id: int = 0
    delete_target_name: str = ""

    def set_search_query(self, value: str) -> None:
        self.search_query = value

    def set_status_filter(self, value: str) -> None:
        self.status_filter = value

    def set_modal_open(self, value: bool) -> None:
        self.modal_open = value

    def set_form_name(self, value: str) -> None:
        self.form_name = value

    def set_form_category(self, value: str) -> None:
        self.form_category = value

    def set_form_description(self, value: str) -> None:
        self.form_description = value

    def set_form_price(self, value: str) -> None:
        self.form_price = value

    def set_form_stock(self, value: str) -> None:
        self.form_stock = value

    def set_form_low_threshold(self, value: str) -> None:
        self.form_low_threshold = value

    def set_form_over_threshold(self, value: str) -> None:
        self.form_over_threshold = value

    def set_delete_modal_open(self, value: bool) -> None:
        self.delete_modal_open = value

    @staticmethod
    def _compute_stock_tag(
        stock: int, low_thresh: int, over_thresh: int
    ) -> tuple[str, str]:
        if stock <= 0:
            return ("Out of Stock", "red")
        if stock <= low_thresh:
            return ("Low Stock", "amber")
        if stock >= over_thresh:
            return ("Over-Stock", "blue")
        return ("In Stock", "jade")

    async def load_all_data(self) -> None:
        ensure_db_seeded()
        self.load_products()
        await self.load_orders()

    @rx.event(background=True)
    async def start_realtime_sync(self):
        """Continuously syncs inventory and orders from SQLite every 2 seconds."""
        async with self:
            if self.is_syncing:
                return
            self.is_syncing = True

        try:
            while True:
                await asyncio.sleep(2)
                async with self:
                    auth = await self.get_state(AuthState)
                    if not auth.is_authenticated:
                        self.is_syncing = False
                        break
                    self.load_products()
                    await self.load_orders()
        except Exception:
            async with self:
                self.is_syncing = False

    def load_products(self) -> None:
        ensure_db_seeded()
        with rx.session() as session:
            db_products = session.exec(
                select(Product).order_by(Product.id.desc())
            ).all()
            items: list[ProductItem] = []
            for p in db_products:
                status, color = self._compute_stock_tag(
                    p.stock, p.low_stock_threshold, p.over_stock_threshold
                )
                items.append(
                    ProductItem(
                        id=p.id or 0,
                        name=p.name,
                        category=p.category,
                        description=p.description or "",
                        price=p.price,
                        price_display=f"${p.price:.2f}",
                        stock=p.stock,
                        low_stock_threshold=p.low_stock_threshold,
                        over_stock_threshold=p.over_stock_threshold,
                        stock_status=status,
                        badge_color=color,
                        is_archived=bool(p.is_archived),
                    )
                )
            self.products = items

    async def load_orders(self) -> None:
        ensure_db_seeded()
        with rx.session() as session:
            db_orders = session.exec(
                select(Order).order_by(Order.id.desc())
            ).all()
            self.orders = [
                OrderItem(
                    id=o.id or 0,
                    username=o.username,
                    items_summary=o.items_summary,
                    total_display=f"${o.total_amount:.2f}",
                    status=o.status,
                    created_at=o.created_at,
                )
                for o in db_orders
            ]

    @rx.var
    def filtered_products(self) -> list[ProductItem]:
        """Admin table filter: supports search, stock status, and Archived filter."""
        query = self.search_query.strip().lower()
        result: list[ProductItem] = []
        for item in self.products:
            matches_query = (
                not query
                or query in item.name.lower()
                or query in item.category.lower()
                or query in item.description.lower()
            )
            if self.status_filter == "All":
                matches_status = True
            elif self.status_filter == "Archived":
                matches_status = item.is_archived
            else:
                matches_status = (
                    not item.is_archived and item.stock_status == self.status_filter
                )
            if matches_query and matches_status:
                result.append(item)
        return result

    @rx.var
    def active_shop_products(self) -> list[ProductItem]:
        """User storefront filter: hides archived items and matches search query."""
        query = self.search_query.strip().lower()
        return [
            item
            for item in self.products
            if not item.is_archived
            and (
                not query
                or query in item.name.lower()
                or query in item.category.lower()
                or query in item.description.lower()
            )
        ]

    @rx.var
    def total_products_count(self) -> int:
        return sum(1 for p in self.products if not p.is_archived)

    @rx.var
    def low_stock_count(self) -> int:
        return sum(
            1
            for p in self.products
            if not p.is_archived and p.stock_status in ("Low Stock", "Out of Stock")
        )

    @rx.var
    def over_stock_count(self) -> int:
        return sum(
            1
            for p in self.products
            if not p.is_archived and p.stock_status == "Over-Stock"
        )

    @rx.var
    def total_orders_count(self) -> int:
        return len(self.orders)

    def open_create_modal(self) -> None:
        self.is_editing = False
        self.editing_product_id = 0
        self.form_name = ""
        self.form_category = "Electronics"
        self.form_description = ""
        self.form_price = ""
        self.form_stock = "10"
        self.form_low_threshold = "5"
        self.form_over_threshold = "50"
        self.modal_open = True

    def open_edit_modal(self, product_id: int) -> None:
        with rx.session() as session:
            product = session.get(Product, product_id)
            if not product:
                return
            self.is_editing = True
            self.editing_product_id = product_id
            self.form_name = product.name
            self.form_category = product.category
            self.form_description = product.description or ""
            self.form_price = f"{product.price:.2f}"
            self.form_stock = str(product.stock)
            self.form_low_threshold = str(product.low_stock_threshold)
            self.form_over_threshold = str(product.over_stock_threshold)
            self.modal_open = True

    def save_product(self):
        name = self.form_name.strip()
        if not name:
            yield rx.toast.error("Product name is required.")
            return

        desc = self.form_description.strip()

        try:
            price = float(self.form_price)
            stock = int(self.form_stock)
            low_thresh = int(self.form_low_threshold)
            over_thresh = int(self.form_over_threshold)
        except ValueError:
            yield rx.toast.error("Please enter valid numeric values for price and stock.")
            return

        if price < 0 or stock < 0 or low_thresh < 0 or over_thresh <= low_thresh:
            yield rx.toast.error(
                "Check values: price/stock must be >= 0 and Over-Stock > Low-Stock."
            )
            return

        with rx.session() as session:
            if self.is_editing:
                product = session.get(Product, self.editing_product_id)
                if product:
                    product.name = name
                    product.category = self.form_category
                    product.description = desc
                    product.price = round(price, 2)
                    product.stock = stock
                    product.low_stock_threshold = low_thresh
                    product.over_stock_threshold = over_thresh
                    session.add(product)
                    session.commit()
                    msg = f"Updated '{name}'."
            else:
                new_product = Product(
                    name=name,
                    category=self.form_category,
                    description=desc,
                    price=round(price, 2),
                    stock=stock,
                    low_stock_threshold=low_thresh,
                    over_stock_threshold=over_thresh,
                    is_archived=False,
                )
                session.add(new_product)
                session.commit()
                msg = f"Added '{name}' to inventory."

        self.modal_open = False
        self.load_products()
        yield rx.toast.success(msg)

    def toggle_archive_product(self, product_id: int):
        with rx.session() as session:
            product = session.get(Product, product_id)
            if not product:
                return
            product.is_archived = not product.is_archived
            status_text = "archived" if product.is_archived else "restored to storefront"
            name = product.name
            session.add(product)
            session.commit()

        self.load_products()
        yield rx.toast.info(f"'{name}' has been {status_text}.")

    def prompt_delete_product(self, product_id: int, product_name: str) -> None:
        self.delete_target_id = product_id
        self.delete_target_name = product_name
        self.delete_modal_open = True

    def confirm_delete_product(self):
        if self.delete_target_id:
            with rx.session() as session:
                product = session.get(Product, self.delete_target_id)
                if product:
                    name = product.name
                    session.delete(product)
                    session.commit()
                    yield rx.toast.warning(f"Permanently deleted '{name}'.")
        self.delete_modal_open = False
        self.delete_target_id = 0
        self.delete_target_name = ""
        self.load_products()

    def adjust_stock(self, product_id: int, delta: int):
        with rx.session() as session:
            product = session.get(Product, product_id)
            if not product:
                return
            new_stock = max(0, product.stock + delta)
            product.stock = new_stock
            session.add(product)
            session.commit()
            name = product.name

        self.load_products()
        yield rx.toast.info(f"Stock updated for {name}: {new_stock} units.")


class CartState(rx.State):
    """Handles User Shopping Cart, live totals, and atomic checkout."""

    cart: list[CartItem] = []

    @rx.var
    def cart_count(self) -> int:
        return sum(item.quantity for item in self.cart)

    @rx.var
    def cart_total(self) -> float:
        return round(sum(item.subtotal for item in self.cart), 2)

    @rx.var
    def cart_total_display(self) -> str:
        return f"${self.cart_total:.2f}"

    def add_to_cart(self, product_id: int):
        with rx.session() as session:
            product = session.get(Product, product_id)
            if not product or product.is_archived or product.stock <= 0:
                yield rx.toast.error("This item is currently unavailable.")
                return

            updated_cart: list[CartItem] = []
            found = False
            for item in self.cart:
                if item.product_id == product_id:
                    found = True
                    if item.quantity + 1 > product.stock:
                        yield rx.toast.warning(
                            f"Only {product.stock} units available in stock."
                        )
                        return
                    new_qty = item.quantity + 1
                    new_sub = round(new_qty * product.price, 2)
                    updated_cart.append(
                        CartItem(
                            product_id=item.product_id,
                            name=product.name,
                            price=product.price,
                            price_display=f"${product.price:.2f}",
                            quantity=new_qty,
                            max_stock=product.stock,
                            subtotal=new_sub,
                            subtotal_display=f"${new_sub:.2f}",
                        )
                    )
                else:
                    updated_cart.append(item)

            if not found:
                updated_cart.append(
                    CartItem(
                        product_id=product_id,
                        name=product.name,
                        price=product.price,
                        price_display=f"${product.price:.2f}",
                        quantity=1,
                        max_stock=product.stock,
                        subtotal=round(product.price, 2),
                        subtotal_display=f"${product.price:.2f}",
                    )
                )

            self.cart = updated_cart
            yield rx.toast.success(f"Added '{product.name}' to cart.")

    def update_quantity(self, product_id: int, delta: int):
        updated_cart: list[CartItem] = []
        for item in self.cart:
            if item.product_id == product_id:
                new_qty = item.quantity + delta
                if new_qty <= 0:
                    continue
                if new_qty > item.max_stock:
                    yield rx.toast.warning(f"Maximum stock ({item.max_stock}) reached.")
                    return
                new_sub = round(new_qty * item.price, 2)
                updated_cart.append(
                    CartItem(
                        product_id=item.product_id,
                        name=item.name,
                        price=item.price,
                        price_display=item.price_display,
                        quantity=new_qty,
                        max_stock=item.max_stock,
                        subtotal=new_sub,
                        subtotal_display=f"${new_sub:.2f}",
                    )
                )
            else:
                updated_cart.append(item)
        self.cart = updated_cart

    def remove_from_cart(self, product_id: int):
        self.cart = [item for item in self.cart if item.product_id != product_id]
        yield rx.toast.info("Item removed from cart.")

    async def checkout(self):
        if not self.cart:
            yield rx.toast.error("Your cart is empty.")
            return

        auth = await self.get_state(AuthState)
        inv = await self.get_state(InventoryState)
        customer_name = auth.current_username or "guest"

        summary_parts: list[str] = []
        total_amount = 0.0

        with rx.session() as session:
            # Verify stock availability and deduct atomically
            for item in self.cart:
                product = session.get(Product, item.product_id)
                if not product or product.is_archived or product.stock < item.quantity:
                    yield rx.toast.error(
                        f"'{item.name}' is no longer available in the requested quantity. Please update your cart."
                    )
                    inv.load_products()
                    return

                product.stock -= item.quantity
                session.add(product)
                line_total = round(product.price * item.quantity, 2)
                total_amount += line_total
                summary_parts.append(f"{product.name} (x{item.quantity})")

            new_order = Order(
                username=customer_name,
                items_summary=", ".join(summary_parts),
                total_amount=round(total_amount, 2),
                status="Completed",
            )
            session.add(new_order)
            session.commit()
            session.refresh(new_order)
            order_id = new_order.id

        # Clear cart and immediately sync Inventory & Order views for both User & Admin
        self.cart = []
        await inv.load_all_data()
        yield rx.toast.success(
            f"Order #{order_id} completed! Inventory has been updated."
        )
