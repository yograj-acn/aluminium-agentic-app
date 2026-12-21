"""LLM factory. Choose Groq or OpenAI with LLM_PROVIDER in .env."""
from functools import lru_cache

from langchain_openai import ChatOpenAI

from app.config import settings


class LLMConfigError(RuntimeError):
    """Raised when the API key for the selected provider is missing."""


@lru_cache(maxsize=1)
def get_llm() -> ChatOpenAI:
    if settings.LLM_PROVIDER == "openai":
        if not settings.OPENAI_API_KEY:
            raise LLMConfigError("OPENAI_API_KEY is not set in .env")
        return ChatOpenAI(
            model=settings.OPENAI_MODEL,
            temperature=settings.LLM_TEMPERATURE,
            api_key=settings.OPENAI_API_KEY,
        )

    if not settings.GROQ_API_KEY:
        raise LLMConfigError("GROQ_API_KEY is not set in .env")
    return ChatOpenAI(
        model=settings.GROQ_MODEL,            # Groq-supported model with reliable tool calling
        temperature=settings.LLM_TEMPERATURE,
        api_key=settings.GROQ_API_KEY,
        base_url=settings.GROQ_BASE_URL,
    )
