"""Tests for run_supervisor() in app/agents/supervisor_agent.py.

Unlike test_crud.py / test_api.py, these call the *real* LangGraph agent,
which makes a real LLM call (Groq or OpenAI, per LLM_PROVIDER in your .env).
They need a valid API key configured there, and will be slower and use
network/tokens. Since LLM wording is not deterministic, assertions check
structural facts (which sub-agent was routed to, what ended up in the
database) rather than exact reply text. Each test uses a unique thread_id
so LangGraph's MemorySaver never carries context from one test into another.
"""
import uuid

from app.agents.supervisor_agent import run_supervisor
from app.db import crud


def _thread_id() -> str:
    return f"test-{uuid.uuid4()}"


def test_run_supervisor_routes_inventory_question_to_production_agent(temp_db):
    result = run_supervisor("What is the available inventory of Rolling Slab?", _thread_id())

    assert result["reply"]
    assert "Production Planning Agent" in result["agents_used"]


# def test_run_supervisor_routes_catalog_question_to_sales_agent(temp_db):
#     result = run_supervisor("Show me the product catalog.", _thread_id())

#     assert result["reply"]
#     assert "Sales Order Agent" in result["agents_used"]


# def test_run_supervisor_allocates_and_orders_across_two_turns(temp_db):
#     """A short conversation spanning both sub-agents; verified via the DB,
#     not the reply text, since that's the one source of truth that doesn't
#     depend on how the LLM chooses to phrase its answer."""
#     thread_id = _thread_id()

#     run_supervisor("Allocate 50 MT of Rolling Slab to Nalco.", thread_id)
#     run_supervisor("Now create a sales order for Nalco for 50 MT of Rolling Slab.", thread_id)

#     orders = crud.get_sales_orders("Nalco")
#     assert len(orders) == 1
#     assert orders[0]["product_name"] == "Rolling Slab"
#     assert orders[0]["quantity_mt"] == 50
#     assert orders[0]["status"] == crud.STATUS_CONFIRMED
