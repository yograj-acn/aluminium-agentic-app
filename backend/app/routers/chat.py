"""Chat endpoint: every message goes through the Supervisor Agent."""
import logging

from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool

from app.agents.llm import LLMConfigError
from app.agents.supervisor_agent import run_supervisor
from app.schemas import ChatRequest, ChatResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/chat", tags=["Chat (Supervisor Agent)"])


@router.post("", response_model=ChatResponse)
async def chat(req: ChatRequest):
    try:
        result = await run_in_threadpool(run_supervisor, req.message, req.thread_id)
    except LLMConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception as exc:  # LLM/network errors should not crash the API
        logger.exception("Supervisor failed")
        raise HTTPException(status_code=502, detail=f"Agent error: {exc}")
    return ChatResponse(thread_id=req.thread_id, **result)
