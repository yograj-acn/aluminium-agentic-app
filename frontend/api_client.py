"""HTTP client the Streamlit app uses to talk to the FastAPI backend."""
import os
from pathlib import Path
from typing import Any, Optional

import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")
CHAT_TIMEOUT = int(os.getenv("CHAT_TIMEOUT_SECONDS", "120"))


class ApiError(Exception):
    pass


def _request(method: str, path: str, timeout: int = 15, **kwargs) -> Any:
    url = f"{BACKEND_URL}{path}"
    try:
        resp = requests.request(method, url, timeout=timeout, **kwargs)
    except requests.ConnectionError:
        raise ApiError(f"Can't reach the backend at {BACKEND_URL}. Start it with the command in commands.md.")
    except requests.Timeout:
        raise ApiError("The backend took too long to answer. Try again.")
    if not resp.ok:
        try:
            detail = resp.json().get("detail", resp.text)
        except ValueError:
            detail = resp.text
        raise ApiError(str(detail))
    return resp.json()


def health() -> dict:
    return _request("GET", "/health", timeout=5)


def chat(message: str, thread_id: str) -> dict:
    return _request("POST", "/api/chat", timeout=CHAT_TIMEOUT, json={"message": message, "thread_id": thread_id})


def inventory() -> list[dict]:
    return _request("GET", "/api/production/inventory")


def allocations(customer_name: Optional[str] = None) -> list[dict]:
    params = {"customer_name": customer_name} if customer_name else None
    return _request("GET", "/api/production/allocations", params=params)


def catalog(available_only: bool = False) -> list[dict]:
    return _request("GET", "/api/sales/catalog", params={"available_only": available_only})


def orders(customer_name: Optional[str] = None) -> list[dict]:
    params = {"customer_name": customer_name} if customer_name else None
    return _request("GET", "/api/sales/orders", params=params)


def reset_db() -> dict:
    return _request("POST", "/api/admin/reset-db")
