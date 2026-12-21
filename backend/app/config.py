"""Application settings, loaded from the project-root .env file."""
import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent   # .../backend
PROJECT_ROOT = BACKEND_DIR.parent                      # .../aluminium-agentic-app

load_dotenv(PROJECT_ROOT / ".env")


def _resolve_path(value: str) -> str:
    """Relative paths in .env are resolved from the project root."""
    path = Path(value)
    return str(path if path.is_absolute() else PROJECT_ROOT / path)


class Settings:
    # ---- LLM ----
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "groq").lower()   # "groq" or "openai"
    LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0"))

    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
    GROQ_BASE_URL: str = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")

    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o")

    # ---- Database ----
    DB_FILE: str = _resolve_path(os.getenv("DB_FILE", "backend/data/aluminium_DB.db"))

    # ---- API ----
    API_HOST: str = os.getenv("API_HOST", "127.0.0.1")
    API_PORT: int = int(os.getenv("API_PORT", "8000"))
    CORS_ORIGINS: list[str] = [
        o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:8501").split(",") if o.strip()
    ]
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO").upper()


settings = Settings()
