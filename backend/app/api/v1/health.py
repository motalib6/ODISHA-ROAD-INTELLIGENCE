"""Health check endpoints."""

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends
from pymongo.database import Database

from app.core.config import settings
from app.database.mongodb import get_db

router = APIRouter(tags=["Health"])


@router.get("/health", summary="Check API and database health")
def health_check(db: Database = Depends(get_db)) -> dict[str, Any]:
    """Return service status and MongoDB connectivity status."""
    db_status = "connected"
    try:
        db.command("ping")
    except Exception:
        db_status = "disconnected"

    return {
        "status": "ok" if db_status == "connected" else "degraded",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "database": db_status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
