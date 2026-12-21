"""Tools used by the Sales Order Agent."""
import logging

from langchain_core.tools import tool

from app.db import crud

logger = logging.getLogger(__name__)


def _inr(value: float) -> str:
    return f"₹{value:,.0f}"


@tool
def get_product_catalog_tool() -> str:
    """Get the aluminium product catalog with category, alloy grade and price per MT (available products only)."""
    logger.info("TOOL get_product_catalog_tool")
    rows = crud.get_catalog(available_only=True)
    if not rows:
        return "Product catalog is currently empty."
    catalog = "\n".join(
        f"{r['product_name']} ({r['category']}, Grade {r['alloy_grade']}) - {_inr(r['price_per_mt'])} per MT"
        for r in rows
    )
    logger.info("TOOL output: Product Catalog:\n%s", catalog)
    return "Product Catalog:\n" + catalog


@tool
def create_sales_order_tool(customer_name: str, product_name: str, quantity_mt: float) -> str:
    """Create a customer sales order and calculate the order value (quantity x price per MT).
    The order is 'Confirmed' if the customer has enough production allocated for the product
    that is not already used by earlier orders, otherwise it is 'Pending Allocation'."""
    logger.info(
        "TOOL create_sales_order_tool | customer=%r product=%r qty=%r", customer_name, product_name, quantity_mt
    )
    try:
        o = crud.create_sales_order(customer_name, product_name, quantity_mt)
    except crud.BusinessError as exc:
        return str(exc)

    msg = (
        f"Sales order created: {o['quantity_mt']} MT of {o['product_name']} for {o['customer_name']}. "
        f"Order ID: {o['order_id']}. Order value: {_inr(o['order_value'])}. Status: {o['status']}."
    )
    if o["status"] == crud.STATUS_PENDING:
        msg += (
            f" Reason: the customer's unused allocation for this product is "
            f"{o['unused_allocation_before_order_mt']} MT, which is less than {o['quantity_mt']} MT. "
            f"Stock must be allocated through production planning before this order can be confirmed."
        )
    logger.info("TOOL output: %s", msg)
    return msg


@tool
def get_order_summary_tool(customer_name: str) -> str:
    """Get all sales orders and the total order value for a customer."""
    logger.info("TOOL get_order_summary_tool | customer=%r", customer_name)
    try:
        s = crud.get_order_summary(customer_name)
    except crud.BusinessError as exc:
        return str(exc)
    if not s["orders"]:
        return f"No sales orders found for customer '{customer_name}'."

    lines = [
        f"Order {o['order_id']}: {o['product_name']} x {o['quantity_mt']} MT = {_inr(o['order_value'])} ({o['status']})"
        for o in s["orders"]
    ]
    summary = "\n".join(lines) + f"\n\nTotal Order Value: {_inr(s['total_order_value'])}"
    logger.info("TOOL output: %s", summary)
    return summary


@tool
def update_product_price_tool(product_name: str, new_price_per_mt: float) -> str:
    """Update the price per MT (in ₹) of a specific product in the product catalog.
    `product_name` and `new_price_per_mt` MUST be passed exactly as the user asked.
    Existing sales orders keep their original order value; only new orders use the new price."""
    logger.info("TOOL update_product_price_tool | product=%r new_price=%r", product_name, new_price_per_mt)
    try:
        u = crud.update_product_price(product_name, new_price_per_mt)
    except crud.BusinessError as exc:
        return str(exc)

    msg = (
        f"Price updated for {u['product_name']}: {_inr(u['old_price_per_mt'])} -> "
        f"{_inr(u['new_price_per_mt'])} per MT."
    )
    logger.info("TOOL output: %s", msg)
    return msg


SALES_ORDER_TOOLS = [
    get_product_catalog_tool,
    create_sales_order_tool,
    get_order_summary_tool,
    update_product_price_tool,
]
