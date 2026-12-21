"""Request/response models for the REST API."""
from typing import Optional

from pydantic import BaseModel, Field


# ---- Chat ----
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, examples=["What is the available inventory?"])
    thread_id: str = Field(..., min_length=1, examples=["session-123"])


class ChatResponse(BaseModel):
    reply: str
    thread_id: str
    agents_used: list[str] = []


# ---- Inventory / allocation ----
class InventoryItem(BaseModel):
    product_name: str
    plant: Optional[str]
    available_qty_mt: float


class Allocation(BaseModel):
    allocation_id: int
    product_name: str
    customer_name: str
    allocated_qty_mt: float


class AllocationRequest(BaseModel):
    product_name: str = Field(..., min_length=1)
    customer_name: str = Field(..., min_length=1)
    quantity_mt: float = Field(..., gt=0)


class AllocationResult(Allocation):
    plant: Optional[str]
    remaining_qty_mt: float


# ---- Catalog / orders ----
class CatalogItem(BaseModel):
    product_name: str
    category: Optional[str]
    alloy_grade: Optional[str]
    price_per_mt: float
    availability: Optional[str]


class PriceUpdateRequest(BaseModel):
    new_price_per_mt: float = Field(..., gt=0)


class PriceUpdateResult(BaseModel):
    product_name: str
    old_price_per_mt: float
    new_price_per_mt: float


class SalesOrder(BaseModel):
    order_id: int
    customer_name: str
    product_name: str
    quantity_mt: float
    order_value: float
    status: Optional[str]


class SalesOrderRequest(BaseModel):
    customer_name: str = Field(..., min_length=1)
    product_name: str = Field(..., min_length=1)
    quantity_mt: float = Field(..., gt=0)


class SalesOrderResult(SalesOrder):
    price_per_mt: float
    allocated_qty_mt: float
    unused_allocation_before_order_mt: float


class OrderSummary(BaseModel):
    customer_name: str
    orders: list[SalesOrder]
    total_order_value: float
