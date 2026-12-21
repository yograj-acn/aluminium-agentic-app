"""Streamlit frontend for the Vedanta Aluminium Production & Sales Order agents."""
import uuid

import pandas as pd
import streamlit as st

import api_client as api

st.set_page_config(page_title="Aluminium Order Desk v2", page_icon="🏭", layout="wide")

# Example prompts taken from the notebook's use cases
EXAMPLES = {
    "Production planning": [
        "What is the available inventory?",
        "Allocate Extrusion Billet 6063",
        "Hindalco Extrusions, 100 MT",
        "Allocate 200 MT of Foundry Alloy Ingot to Sterling Castings",
        "How much Extrusion Billet 6063 is available now?",
    ],
    "Sales orders": [
        "What aluminium products are available for sale?",
        "I want to create an order for 50 MT of Extrusion Billet 6063",
        "Create an order for 150 MT of Extrusion Billet 6063 for Hindalco Extrusions",
        "Create an order for 20 MT of Flat Rolled Coil for Sterling Castings",
        "I want the order summary",
    ],
    "Price update": [
        "Update the price of Rolling Slab to 262000 per MT",
    ],
}


# --------------------------------------------------------------------------- session state
def new_conversation() -> None:
    st.session_state.thread_id = f"ui-{uuid.uuid4().hex[:12]}"
    st.session_state.messages = []


if "thread_id" not in st.session_state:
    new_conversation()


def queue_prompt(text: str) -> None:
    st.session_state.pending_prompt = text


def inr(value: float) -> str:
    return f"₹{value:,.0f}"


def load(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs), None
    except api.ApiError as exc:
        return None, str(exc)


# --------------------------------------------------------------------------- sidebar
with st.sidebar:
    st.subheader("Backend")
    status, err = load(api.health)
    if err:
        st.error(err)
    elif not status["llm_ready"]:
        st.warning(f"Backend is up, but the model isn't configured: {status['llm_error']}")
    else:
        st.success(f"Connected · model provider: {status['llm_provider']}")

    st.subheader("Conversation")
    st.caption(f"Session ID: `{st.session_state.thread_id}`")
    st.button("Start new conversation", on_click=new_conversation, use_container_width=True)

    st.subheader("Try a use case")
    for group, prompts in EXAMPLES.items():
        with st.expander(group):
            for p in prompts:
                st.button(p, key=f"ex-{p}", on_click=queue_prompt, args=(p,), use_container_width=True)

    st.subheader("Sample data")
    if st.button("Reset database", use_container_width=True, help="Restores the original stock, prices and clears all orders"):
        _, err = load(api.reset_db)
        if err:
            st.error(err)
        else:
            new_conversation()  # old chat memory would refer to data that no longer exists
            st.toast("Database reset to sample data. Started a new conversation.")


# --------------------------------------------------------------------------- header
st.title("Aluminium Order Desk")
st.write(
    "Ask about stock, allocate production to customers, and create sales orders. "
    "A supervisor agent passes each request to the production planning or sales order agent."
)

chat_tab, inventory_tab, catalog_tab, orders_tab = st.tabs(
    ["Assistant", "Inventory & allocations", "Product catalog", "Sales orders"]
)

# --------------------------------------------------------------------------- chat
with chat_tab:
    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            if m.get("agents"):
                st.caption("Handled by: " + ", ".join(m["agents"]))

    if not st.session_state.messages:
        st.info("Type a request below or pick a use case from the sidebar.")

    typed = st.chat_input("e.g. Allocate 100 MT of Extrusion Billet 6063 to Hindalco Extrusions")
    prompt = typed or st.session_state.pop("pending_prompt", None)

    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Working on it..."):
                result, err = load(api.chat, prompt, st.session_state.thread_id)
            if err:
                reply, agents = f"**Request failed:** {err}", []
                st.error(err)
            else:
                reply, agents = result["reply"], result["agents_used"]
                st.markdown(reply)
                if agents:
                    st.caption("Handled by: " + ", ".join(agents))
        st.session_state.messages.append({"role": "assistant", "content": reply, "agents": agents})

# Data tabs are rendered after the chat, so they show changes the agents just made.

# --------------------------------------------------------------------------- inventory
with inventory_tab:
    inv, err = load(api.inventory)
    if err:
        st.error(err)
    else:
        df = pd.DataFrame(inv)
        c1, c2, c3 = st.columns(3)
        c1.metric("Total stock", f"{df['available_qty_mt'].sum():,.0f} MT")
        c2.metric("Products in stock", int((df["available_qty_mt"] > 0).sum()))
        c3.metric("Plants", df["plant"].nunique())

        st.subheader("Stock by product")
        st.dataframe(
            df.rename(columns={"product_name": "Product", "plant": "Plant", "available_qty_mt": "Available (MT)"}),
            hide_index=True,
            use_container_width=True,
        )
        st.bar_chart(df.set_index("product_name")["available_qty_mt"], y_label="MT", x_label="")

    st.subheader("Production allocations")
    allocs, err = load(api.allocations)
    if err:
        st.error(err)
    elif not allocs:
        st.caption("No stock allocated yet. Ask the assistant to allocate a product to a customer.")
    else:
        st.dataframe(
            pd.DataFrame(allocs).rename(columns={
                "allocation_id": "ID", "product_name": "Product",
                "customer_name": "Customer", "allocated_qty_mt": "Allocated (MT)",
            }),
            hide_index=True,
            use_container_width=True,
        )

# --------------------------------------------------------------------------- catalog
with catalog_tab:
    cat, err = load(api.catalog, available_only=False)
    if err:
        st.error(err)
    else:
        df = pd.DataFrame(cat)
        df["price_per_mt"] = df["price_per_mt"].map(inr)
        st.dataframe(
            df.rename(columns={
                "product_name": "Product", "category": "Category", "alloy_grade": "Alloy grade",
                "price_per_mt": "Price per MT", "availability": "Availability",
            }),
            hide_index=True,
            use_container_width=True,
        )
        st.caption("Products marked “not available” can't be ordered. To change a price, ask the assistant.")

# --------------------------------------------------------------------------- orders
with orders_tab:
    customer = st.text_input("Filter by customer", placeholder="e.g. Hindalco Extrusions")
    rows, err = load(api.orders, customer.strip() or None)
    if err:
        st.error(err)
    elif not rows:
        st.caption("No sales orders yet." if not customer else f"No sales orders for “{customer}”.")
    else:
        df = pd.DataFrame(rows)
        c1, c2, c3 = st.columns(3)
        c1.metric("Orders", len(df))
        c2.metric("Total value", inr(df["order_value"].sum()))
        c3.metric("Pending allocation", int((df["status"] == "Pending Allocation").sum()))

        df["order_value"] = df["order_value"].map(inr)
        st.dataframe(
            df.rename(columns={
                "order_id": "Order ID", "customer_name": "Customer", "product_name": "Product",
                "quantity_mt": "Quantity (MT)", "order_value": "Order value", "status": "Status",
            }),
            hide_index=True,
            use_container_width=True,
        )
