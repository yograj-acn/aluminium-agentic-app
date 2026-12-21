"""Integration tests for the non-LLM REST endpoints, using FastAPI's
TestClient (so no backend server needs to be running). The `client`
fixture (see conftest.py) wires each test to its own temp_db.
"""


def test_health_reports_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_list_inventory_returns_seeded_rows(client):
    response = client.get("/api/production/inventory")

    assert response.status_code == 200
    products = [row["product_name"] for row in response.json()]
    assert "Primary Aluminium Ingot" in products


def test_allocate_then_create_order_is_confirmed(client):
    alloc = client.post(
        "/api/production/allocations",
        json={"product_name": "EC Grade Wire Rod", "customer_name": "Nalco", "quantity_mt": 20},
    )
    assert alloc.status_code == 201

    order = client.post(
        "/api/sales/orders",
        json={"customer_name": "Nalco", "product_name": "EC Grade Wire Rod", "quantity_mt": 20},
    )
    assert order.status_code == 201
    assert order.json()["status"] == "Confirmed"


def test_allocate_invalid_quantity_returns_400(client):
    response = client.post(
        "/api/production/allocations",
        json={"product_name": "EC Grade Wire Rod", "customer_name": "Nalco", "quantity_mt": 999999},
    )

    assert response.status_code == 400
    assert "available" in response.json()["detail"]


def test_reset_db_endpoint_restores_sample_data(client):
    client.post(
        "/api/production/allocations",
        json={"product_name": "EC Grade Wire Rod", "customer_name": "Nalco", "quantity_mt": 20},
    )

    reset = client.post("/api/admin/reset-db")
    assert reset.status_code == 200

    allocations = client.get("/api/production/allocations").json()
    assert allocations == []
