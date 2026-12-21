from fastapi import APIRouter

from app.db.database import init_db

router = APIRouter(prefix="/api/admin", tags=["Admin"])


@router.post("/reset-db")
def reset_db():
    """Drop all tables and reload the sample data (allocation and order IDs restart at 1)."""
    init_db(reset=True)
    return {"status": "ok", "message": "Database reset to sample data."}
