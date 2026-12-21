"""FastAPI entry point for the Aluminium Production & Sales Order agentic application."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.db.crud import BusinessError
from app.db.database import init_db
from app.routers import admin, chat, health, production, sales

logging.basicConfig(
    level=settings.LOG_LEVEL,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("aluminium_api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()  # creates tables and seeds sample data only if the DB is empty
    logger.info("API started (LLM provider: %s)", settings.LLM_PROVIDER)
    yield


app = FastAPI(
    title="Vedanta Aluminium - Production & Sales Order Agents",
    description="Supervisor agent routing to Production Planning and Sales Order agents over SQLite.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(BusinessError)
async def business_error_handler(request: Request, exc: BusinessError):
    return JSONResponse(status_code=400, content={"detail": str(exc)})


app.include_router(health.router)
app.include_router(chat.router)
app.include_router(production.router)
app.include_router(sales.router)
app.include_router(admin.router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host=settings.API_HOST, port=settings.API_PORT, reload=True)
