"""Data access and business rules.

Agent tools and REST routers both call these functions, so the rules
(validation, allocation checks, order status) live in exactly one place.
"""
from typing import Optional

from app.db.database import db_cursor

STATUS_CONFIRMED = "Confirmed"
STATUS_PENDING = "Pending Allocation"


class BusinessError(ValueError):
    """A request that breaks a business rule (bad quantity, unknown product, not enough stock...)."""


# --------------------------------------------------------------------------- helpers
def _validate_quantity(quantity_mt) -> float:
    try:
        qty = float(quantity_mt)
    except (TypeError, ValueError):
        raise BusinessError(f"{quantity_mt} is not a valid quantity. Quantity must be greater than 0 MT.")
    if qty <= 0:
        raise BusinessError(f"{quantity_mt} is not a valid quantity. Quantity must be greater than 0 MT.")
    return qty


def _validate_name(value: str, label: str) -> str:
    value = (value or "").strip()
    if not value:
        raise BusinessError(f"{label} is required.")
    return value


# --------------------------------------------------------------------------- reads
def get_inventory(product_name: Optional[str] = None, in_stock_only: bool = False) -> list[dict]:
    query = "SELECT product_name, plant, available_qty_mt FROM inventory"
    params: tuple = ()
    if product_name:
        query += " WHERE LOWER(product_name) = LOWER(?)"
        params = (product_name.strip(),)
    elif in_stock_only:
        query += " WHERE available_qty_mt > 0"
    with db_cursor() as cur:
        return [dict(r) for r in cur.execute(query, params).fetchall()]


def get_allocations(customer_name: Optional[str] = None) -> list[dict]:
    query = "SELECT allocation_id, product_name, customer_name, allocated_qty_mt FROM production_allocations"
    params: tuple = ()
    if customer_name:
        query += " WHERE LOWER(customer_name) = LOWER(?)"
        params = (customer_name.strip(),)
    with db_cursor() as cur:
        return [dict(r) for r in cur.execute(query + " ORDER BY allocation_id", params).fetchall()]


def get_catalog(available_only: bool = True) -> list[dict]:
    query = "SELECT product_name, category, alloy_grade, price_per_mt, availability FROM product_catalog"
    if available_only:
        query += " WHERE availability = 'available'"
    with db_cursor() as cur:
        return [dict(r) for r in cur.execute(query).fetchall()]


def get_sales_orders(customer_name: Optional[str] = None) -> list[dict]:
    query = "SELECT order_id, customer_name, product_name, quantity_mt, order_value, status FROM sales_orders"
    params: tuple = ()
    if customer_name:
        query += " WHERE LOWER(customer_name) = LOWER(?)"
        params = (customer_name.strip(),)
    with db_cursor() as cur:
        return [dict(r) for r in cur.execute(query + " ORDER BY order_id", params).fetchall()]


def get_order_summary(customer_name: str) -> dict:
    customer_name = _validate_name(customer_name, "Customer name")
    orders = get_sales_orders(customer_name)
    return {
        "customer_name": customer_name,
        "orders": orders,
        "total_order_value": sum(o["order_value"] for o in orders),
    }


# --------------------------------------------------------------------------- writes
def allocate_production(product_name: str, customer_name: str, quantity_mt: float) -> dict:
    """Reserve stock for a customer. Never allocates a different quantity than asked."""
    product_name = _validate_name(product_name, "Product name")
    customer_name = _validate_name(customer_name, "Customer name")
    qty = _validate_quantity(quantity_mt)

    with db_cursor(commit=True) as cur:
        row = cur.execute(
            "SELECT product_name, plant, available_qty_mt FROM inventory WHERE LOWER(product_name) = LOWER(?)",
            (product_name,),
        ).fetchone()
        if not row:
            raise BusinessError(f"Product '{product_name}' not found in inventory.")

        actual_name, plant, available = row["product_name"], row["plant"], row["available_qty_mt"]
        if available < qty:
            raise BusinessError(
                f"Cannot allocate {qty} MT of '{actual_name}'. Only {available} MT is available at {plant}."
            )

        # Conditional update guards against two requests racing for the same stock
        cur.execute(
            "UPDATE inventory SET available_qty_mt = available_qty_mt - ? "
            "WHERE product_name = ? AND available_qty_mt >= ?",
            (qty, actual_name, qty),
        )
        if cur.rowcount == 0:
            raise BusinessError(f"Stock of '{actual_name}' changed while allocating. Please check inventory again.")

        cur.execute(
            "INSERT INTO production_allocations (product_name, customer_name, allocated_qty_mt) VALUES (?, ?, ?)",
            (actual_name, customer_name, qty),
        )
        allocation_id = cur.lastrowid

    return {
        "allocation_id": allocation_id,
        "product_name": actual_name,
        "customer_name": customer_name,
        "allocated_qty_mt": qty,
        "plant": plant,
        "remaining_qty_mt": available - qty,
    }


def create_sales_order(customer_name: str, product_name: str, quantity_mt: float) -> dict:
    """Create an order. 'Confirmed' only if the customer's unused allocation covers it."""
    customer_name = _validate_name(customer_name, "Customer name")
    product_name = _validate_name(product_name, "Product name")
    qty = _validate_quantity(quantity_mt)

    with db_cursor(commit=True) as cur:
        row = cur.execute(
            "SELECT product_name, price_per_mt, availability FROM product_catalog WHERE LOWER(product_name) = LOWER(?)",
            (product_name,),
        ).fetchone()
        if not row:
            raise BusinessError(f"Product '{product_name}' not found in catalog.")

        actual_name, price, availability = row["product_name"], row["price_per_mt"], row["availability"]
        if availability != "available":
            raise BusinessError(f"Sorry, '{actual_name}' is in the catalog but is not available for sale right now.")

        allocated = cur.execute(
            "SELECT COALESCE(SUM(allocated_qty_mt), 0) FROM production_allocations "
            "WHERE product_name = ? AND LOWER(customer_name) = LOWER(?)",
            (actual_name, customer_name),
        ).fetchone()[0]
        already_ordered = cur.execute(
            "SELECT COALESCE(SUM(quantity_mt), 0) FROM sales_orders "
            "WHERE product_name = ? AND LOWER(customer_name) = LOWER(?)",
            (actual_name, customer_name),
        ).fetchone()[0]

        unused_allocation = allocated - already_ordered
        status = STATUS_CONFIRMED if unused_allocation >= qty else STATUS_PENDING
        order_value = qty * price

        cur.execute(
            "INSERT INTO sales_orders (customer_name, product_name, quantity_mt, order_value, status) "
            "VALUES (?, ?, ?, ?, ?)",
            (customer_name, actual_name, qty, order_value, status),
        )
        order_id = cur.lastrowid

    return {
        "order_id": order_id,
        "customer_name": customer_name,
        "product_name": actual_name,
        "quantity_mt": qty,
        "price_per_mt": price,
        "order_value": order_value,
        "status": status,
        "allocated_qty_mt": allocated,
        "unused_allocation_before_order_mt": max(unused_allocation, 0),
    }


def update_product_price(product_name: str, new_price_per_mt: float) -> dict:
    """Hands-on exercise: change a product's price in product_catalog."""
    product_name = _validate_name(product_name, "Product name")
    try:
        new_price = float(new_price_per_mt)
    except (TypeError, ValueError):
        raise BusinessError(f"{new_price_per_mt} is not a valid price. Price must be greater than 0.")
    if new_price <= 0:
        raise BusinessError(f"{new_price_per_mt} is not a valid price. Price must be greater than 0.")

    with db_cursor(commit=True) as cur:
        row = cur.execute(
            "SELECT product_name, price_per_mt FROM product_catalog WHERE LOWER(product_name) = LOWER(?)",
            (product_name,),
        ).fetchone()
        if not row:
            raise BusinessError(f"Product '{product_name}' not found in catalog.")
        actual_name, old_price = row["product_name"], row["price_per_mt"]
        cur.execute(
            "UPDATE product_catalog SET price_per_mt = ? WHERE product_name = ?",
            (new_price, actual_name),
        )

    return {"product_name": actual_name, "old_price_per_mt": old_price, "new_price_per_mt": new_price}
