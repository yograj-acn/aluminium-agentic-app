"""Direct (non-LLM) endpoints for catalog, prices and sales orders."""
from typing import Optional

from fastapi import APIRouter

from app.db import crud
from app.schemas import (
    CatalogItem,
    OrderSummary,
    PriceUpdateRequest,
    PriceUpdateResult,
    SalesOrder,
    SalesOrderRequest,
    SalesOrderResult,
)

router = APIRouter(prefix="/api/sales", tags=["Sales Orders"])


@router.get("/catalog", response_model=list[CatalogItem])
def list_catalog(available_only: bool = True):
    return crud.get_catalog(available_only)


@router.patch("/catalog/{product_name}/price", response_model=PriceUpdateResult)
def update_price(product_name: str, req: PriceUpdateRequest):
    return crud.update_product_price(product_name, req.new_price_per_mt)


@router.get("/orders", response_model=list[SalesOrder])
def list_orders(customer_name: Optional[str] = None):
    return crud.get_sales_orders(customer_name)


@router.post("/orders", response_model=SalesOrderResult, status_code=201)
def create_order(req: SalesOrderRequest):
    return crud.create_sales_order(req.customer_name, req.product_name, req.quantity_mt)


@router.get("/orders/summary/{customer_name}", response_model=OrderSummary)
def order_summary(customer_name: str):
    return crud.get_order_summary(customer_name)
