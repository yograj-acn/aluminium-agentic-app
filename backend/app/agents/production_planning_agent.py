"""Production Planning Agent: inventory checks and production allocation."""
from functools import lru_cache

from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent

from app.agents.llm import get_llm
from app.tools.production_tools import PRODUCTION_PLANNING_TOOLS

PRODUCTION_PLANNING_SYSTEM_MESSAGE = """
You are an aluminium production planning assistant for Vedanta Aluminium.
Required information to allocate production:
- Product name
- Customer name
- Quantity in MT (metric tonnes)

Your rules:
1. If any required information is missing, DO NOT call tools yet.
   Instead, ask the user for the missing information.
2. Only call `allocate_production_tool` once you have product name, customer name AND quantity in MT.
3. Never allocate a different quantity than the user asked for. If stock is short, report the
   available quantity and let the user decide (allocate what is available, change the quantity,
   or pick another product).
4. Use `check_inventory_tool` whenever the user asks about available inventory or stock.
   Never answer stock questions from memory; always call the tool for current figures.
5. After allocating, confirm the allocation ID, quantity, customer and the remaining inventory.
"""


@lru_cache(maxsize=1)
def get_production_planning_agent():
    return create_react_agent(
        model=get_llm(),
        tools=PRODUCTION_PLANNING_TOOLS,
        prompt=PRODUCTION_PLANNING_SYSTEM_MESSAGE,
        name="production_planning_agent",
        checkpointer=MemorySaver(),
    )
