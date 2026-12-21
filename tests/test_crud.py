"""Unit tests for app/db/crud.py — the business-rule layer, tested directly
(no HTTP involved). Every test takes `temp_db` as an argument, so pytest
rebuilds a fresh seeded database before each one runs.
"""
import pytest

from app.db import crud


def test_get_catalog_available_only_filters_out_of_stock_products(temp_db):
    catalog = crud.get_catalog(available_only=True)
    names = [item["product_name"] for item in catalog]

    assert "Flat Rolled Coil" not in names  # seeded as "not available"
    assert "Primary Aluminium Ingot" in names


def test_allocate_production_reduces_remaining_inventory(temp_db):
    result = crud.allocate_production("Extrusion Billet 6063", "Hindalco Extrusions", 100)

    assert result["allocated_qty_mt"] == 100
    assert result["remaining_qty_mt"] == 700  # seeded at 800 MT


def test_allocate_production_rejects_more_than_available_stock(temp_db):
    with pytest.raises(crud.BusinessError, match="Only 800.0 MT is available"):
        crud.allocate_production("Extrusion Billet 6063", "Hindalco Extrusions", 5000)


@pytest.mark.parametrize("bad_quantity", [0, -10, "not-a-number"])
def test_allocate_production_rejects_invalid_quantities(temp_db, bad_quantity):
    with pytest.raises(crud.BusinessError):
        crud.allocate_production("Extrusion Billet 6063", "Hindalco Extrusions", bad_quantity)


def test_order_is_confirmed_when_fully_covered_by_allocation(temp_db):
    crud.allocate_production("Rolling Slab", "Nalco", 50)

    order = crud.create_sales_order("Nalco", "Rolling Slab", 50)

    assert order["status"] == crud.STATUS_CONFIRMED


def test_order_is_pending_when_no_allocation_exists(temp_db):
    order = crud.create_sales_order("Nalco", "Rolling Slab", 50)

    assert order["status"] == crud.STATUS_PENDING
