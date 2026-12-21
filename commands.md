# Commands

Run every command from the project root (`aluminium-agentic-app/`). You need Python 3.10 or newer.

## Project layout

```
aluminium-agentic-app/
├── .env                      # your keys and settings (not committed)
├── .env.example              # template for .env
├── .gitignore
├── .streamlit/config.toml    # Streamlit theme and port
├── commands.md
├── requirements.txt
├── backend/
│   ├── data/                 # SQLite file is created here on first start
│   └── app/
│       ├── main.py           # FastAPI app, CORS, router registration
│       ├── config.py         # reads .env
│       ├── agents/           # llm.py, production_planning_agent.py, sales_order_agent.py, supervisor_agent.py
│       ├── tools/            # production_tools.py, sales_tools.py
│       ├── db/               # database.py (schema + seed), crud.py (business rules)
│       ├── routers/          # health, chat, production, sales, admin
│       └── schemas/          # Pydantic request/response models
└── frontend/
    ├── streamlit_app.py      # UI
    └── api_client.py         # calls the FastAPI backend
```

## 1. Set up

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Open `.env` and set `GROQ_API_KEY`. To use OpenAI instead, set `LLM_PROVIDER=openai` and `OPENAI_API_KEY`.

## 2. Start the backend (terminal 1)

```bash
uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

The database is created and seeded on first start. API docs: http://127.0.0.1:8000/docs

## 3. Start the frontend (terminal 2, venv activated)

```bash
streamlit run frontend/streamlit_app.py
```

Open http://localhost:8501

## 4. Test the API without the UI

```bash
# Health and model configuration
curl http://127.0.0.1:8000/health

# Chat through the supervisor agent (reuse the same thread_id for follow-ups)
curl -X POST http://127.0.0.1:8000/api/chat -H "Content-Type: application/json" \
  -d '{"message": "Allocate Extrusion Billet 6063", "thread_id": "demo-1"}'
curl -X POST http://127.0.0.1:8000/api/chat -H "Content-Type: application/json" \
  -d '{"message": "Hindalco Extrusions, 100 MT", "thread_id": "demo-1"}'

# Price update through the agents (hands-on exercise)
curl -X POST http://127.0.0.1:8000/api/chat -H "Content-Type: application/json" \
  -d '{"message": "Update the price of Rolling Slab to 262000 per MT", "thread_id": "demo-1"}'

# Read data directly
curl http://127.0.0.1:8000/api/production/inventory
curl http://127.0.0.1:8000/api/production/allocations
curl "http://127.0.0.1:8000/api/sales/catalog?available_only=false"
curl http://127.0.0.1:8000/api/sales/orders
curl "http://127.0.0.1:8000/api/sales/orders/summary/Hindalco%20Extrusions"

# Reset the database to the sample data
curl -X POST http://127.0.0.1:8000/api/admin/reset-db
```

On Windows PowerShell, use `curl.exe` and escape the inner quotes, or use the Swagger page at `/docs`.

## 5. Run the test suite

```bash
pip install -r requirements.txt   # adds pytest + httpx
pytest -v
```

Tests live in `tests/`:
- `test_crud.py` / `test_api.py` — business rules and REST endpoints, run against a
  throwaway SQLite file per test, so they never touch `backend/data/aluminium_DB.db`
  or require the backend server to be running. No API key needed.
- `test_supervisor_agent.py` / `test_chat_api.py` — the Supervisor agent and the
  `/api/chat` endpoint, calling the **real** LangGraph agent and LLM. These need
  `GROQ_API_KEY` (or `OPENAI_API_KEY`) set in `.env`, are slower, and use tokens.

## Notes

- Conversation memory uses LangGraph `MemorySaver`, which lives in memory. Restarting the backend clears chat history, but the SQLite data stays.
- Restarting the backend does not reset data. Use the "Reset database" button or the reset endpoint.
- Each Streamlit session has its own `thread_id`, so separate browser tabs have separate conversations.







.md (Markdown)

Ctrl + Shift + V

Preview