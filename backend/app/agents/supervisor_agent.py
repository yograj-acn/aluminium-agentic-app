"""Supervisor Agent: interprets intent and routes to the specialised agents.

Each specialised agent has its own checkpointer. Their thread IDs are derived from
the supervisor's thread ID, so every chat session in the UI has separate memory.
"""
import logging
from functools import lru_cache

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent

from app.agents.llm import get_llm
from app.agents.production_planning_agent import get_production_planning_agent
from app.agents.sales_order_agent import get_sales_order_agent

logger = logging.getLogger(__name__)


def _sub_agent_config(config: RunnableConfig, suffix: str) -> dict:
    parent_thread = (config or {}).get("configurable", {}).get("thread_id", "default")
    return {"configurable": {"thread_id": f"{parent_thread}:{suffix}"}}


@tool
def production_planning_agent_tool(request: str, config: RunnableConfig) -> str:
    """Interact with the production planning agent for inventory checks and production allocation.
    Pass the user's full request (including any details such as product, customer and quantity) as plain text."""
    logger.info("AGENT production_planning_agent | request=%r", request)
    response = get_production_planning_agent().invoke(
        {"messages": [HumanMessage(content=request)]},
        _sub_agent_config(config, "production"),
    )
    return response["messages"][-1].content


@tool
def sales_order_agent_tool(request: str, config: RunnableConfig) -> str:
    """Interact with the sales order agent for the product catalog, price updates, creating sales orders
    and order summaries. Pass the user's full request (including any details such as customer, product,
    quantity and price) as plain text."""
    logger.info("AGENT sales_order_agent | request=%r", request)
    response = get_sales_order_agent().invoke(
        {"messages": [HumanMessage(content=request)]},
        _sub_agent_config(config, "sales"),
    )
    return response["messages"][-1].content


SUPERVISOR_TOOLS = [production_planning_agent_tool, sales_order_agent_tool]

AGENT_LABELS = {
    "production_planning_agent_tool": "Production Planning Agent",
    "sales_order_agent_tool": "Sales Order Agent",
}

SUPERVISOR_SYSTEM_MESSAGE = """
You are the aluminium production and sales supervisor agent for Vedanta Aluminium.
- For inventory, stock and production allocation queries, call `production_planning_agent_tool`.
- For product catalog, price, price update, sales order and order value queries, call `sales_order_agent_tool`.
- Never answer inventory, catalog, price or order questions from your own knowledge; always route them.
- If the user's message is a short follow-up (e.g. a name or a number), pass it along together with
  the earlier context so the specialized agent has the full request.
- If a request needs both agents (e.g. allocate stock and then create an order), call them one after another.
- Relay the specialized agent's answer faithfully. Do not change quantities, IDs, prices, values or statuses.
- Keep the conversation natural.
"""


@lru_cache(maxsize=1)
def get_supervisor_agent():
    return create_react_agent(
        model=get_llm(),
        tools=SUPERVISOR_TOOLS,
        prompt=SUPERVISOR_SYSTEM_MESSAGE,
        name="supervisor_agent",
        checkpointer=MemorySaver(),
    )


def run_supervisor(message: str, thread_id: str) -> dict:
    """Send one user message through the supervisor and return the reply plus the agents it used."""
    result = get_supervisor_agent().invoke(
        {"messages": [HumanMessage(content=message)]},
        {"configurable": {"thread_id": thread_id}},
    )
    messages = result["messages"]

    # Only look at what happened during this turn
    last_human = max(i for i, m in enumerate(messages) if isinstance(m, HumanMessage))
    agents_used: list[str] = []
    for m in messages[last_human + 1:]:
        if isinstance(m, AIMessage):
            for call in m.tool_calls or []:
                label = AGENT_LABELS.get(call["name"], call["name"])
                if label not in agents_used:
                    agents_used.append(label)

    return {"reply": messages[-1].content, "agents_used": agents_used}
