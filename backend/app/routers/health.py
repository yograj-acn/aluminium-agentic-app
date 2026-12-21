from fastapi import APIRouter

from app.agents.llm import LLMConfigError, get_llm
from app.config import settings

router = APIRouter(tags=["Health"])


@router.get("/health")
def health():
    try:
        get_llm()
        llm_ready, llm_error = True, None
    except LLMConfigError as exc:
        llm_ready, llm_error = False, str(exc)
    return {
        "status": "ok",
        "llm_provider": settings.LLM_PROVIDER,
        "llm_ready": llm_ready,
        "llm_error": llm_error,
    }
