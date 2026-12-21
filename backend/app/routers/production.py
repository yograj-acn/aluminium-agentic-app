"""Direct (non-LLM) endpoints for inventory and production allocation."""
from typing import Optional

from fastapi import APIRouter

from app.db import crud
from app.schemas import Allocation, AllocationRequest, AllocationResult, InventoryItem

router = APIRouter(prefix="/api/production", tags=["Production Planning"])


@router.get("/inventory", response_model=list[InventoryItem])
def list_inventory(product_name: Optional[str] = None, in_stock_only: bool = False):
    return crud.get_inventory(product_name, in_stock_only)


@router.get("/allocations", response_model=list[Allocation])
def list_allocations(customer_name: Optional[str] = None):
    return crud.get_allocations(customer_name)


@router.post("/allocations", response_model=AllocationResult, status_code=201)
def allocate(req: AllocationRequest):
    return crud.allocate_production(req.product_name, req.customer_name, req.quantity_mt)
