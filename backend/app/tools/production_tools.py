"""Tools used by the Production Planning Agent."""
import logging

from langchain_core.tools import tool

from app.db import crud

logger = logging.getLogger(__name__)


@tool
def check_inventory_tool(product_name: str = "") -> str:
    """Check the available aluminium inventory (in MT) and the plant holding it.
    Pass `product_name` to check one product, or leave it empty to list all products with stock."""
    logger.info("TOOL check_inventory_tool | product_name=%r", product_name)

    rows = crud.get_inventory(product_name or None, in_stock_only=not product_name)
    if not rows:
        return f"No inventory found for '{product_name}'." if product_name else "No inventory available."

    result = "Available inventory:\n" + "\n".join(
        f"{r['product_name']} ({r['plant']}) - {r['available_qty_mt']} MT" for r in rows
    )
    logger.info("TOOL output: %s", result)
    return result


@tool
def allocate_production_tool(product_name: str, customer_name: str, quantity_mt: float) -> str:
    """Allocate available inventory of a SPECIFIC product to a customer's demand.
    `product_name`, `customer_name` and `quantity_mt` MUST be passed exactly as the user asked.
    The tool checks that the product exists and enough quantity is available.
    If not, it returns an error message instead of allocating a different quantity."""
    logger.info(
        "TOOL allocate_production_tool | product=%r customer=%r qty=%r", product_name, customer_name, quantity_mt
    )
    try:
        a = crud.allocate_production(product_name, customer_name, quantity_mt)
    except crud.BusinessError as exc:
        return str(exc)

    msg = (
        f"Allocated {a['allocated_qty_mt']} MT of {a['product_name']} to {a['customer_name']} "
        f"from {a['plant']}. Allocation ID: {a['allocation_id']}. "
        f"Remaining inventory: {a['remaining_qty_mt']} MT."
    )
    logger.info("TOOL output: %s", msg)
    return msg


PRODUCTION_PLANNING_TOOLS = [check_inventory_tool, allocate_production_tool]
