"""Integration tests for POST /api/chat (app/routers/chat.py).

These go through the full stack: FastAPI -> run_supervisor() -> the real
LangGraph Supervisor agent -> a real LLM call (Groq or OpenAI, per
LLM_PROVIDER in your .env). They need a valid API key configured there.
As in test_supervisor_agent.py, assertions lean on DB state rather than
exact reply wording, since the LLM's phrasing isn't deterministic.
"""
import uuid


def _thread_id() -> str:
    return f"test-{uuid.uuid4()}"


def test_chat_endpoint_routes_to_production_agent(client):
    response = client.post(
        "/api/chat",
        json={
            "message": "What is the available inventory of Primary Aluminium Ingot?",
            "thread_id": _thread_id(),
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["reply"]
    assert "Production Planning Agent" in body["agents_used"]


# def test_chat_endpoint_creates_a_confirmed_order_end_to_end(client):
#     thread_id = _thread_id()

#     client.post(
#         "/api/chat",
#         json={"message": "Allocate 20 MT of EC Grade Wire Rod to Nalco.", "thread_id": thread_id},
#     )
#     client.post(
#         "/api/chat",
#         json={
#             "message": "Now create a sales order for Nalco for 20 MT of EC Grade Wire Rod.",
#             "thread_id": thread_id,
#         },
#     )

#     orders = client.get("/api/sales/orders", params={"customer_name": "Nalco"}).json()
#     assert len(orders) == 1
#     assert orders[0]["status"] == "Confirmed"


# def test_chat_endpoint_rejects_a_request_missing_thread_id(client):
#     """Pure request validation — fails before run_supervisor is ever called,
#     so no LLM call or API key is needed for this one."""
#     response = client.post("/api/chat", json={"message": "Hi"})

#     assert response.status_code == 422
