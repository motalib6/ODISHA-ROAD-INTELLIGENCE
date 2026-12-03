"""Health check endpoints."""

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends
from pymongo.database import Database
from pymongo.errors import PyMongoError

from app.core.config import settings
from app.database.mongodb import get_db, ping_database
from app.database.schemas import TARGET_COLLECTIONS

router = APIRouter(tags=["Health"])


@router.get("/health", summary="Check API and database health")
def health_check(db: Database = Depends(get_db)) -> dict[str, Any]:
    """Return service status, MongoDB connectivity, latency, and collection readiness."""
    connected, latency_ms = ping_database(db)
    db_status = "connected" if connected else "disconnected"
    database_name = getattr(db, "name", None) or settings.MONGODB_DB_NAME

    present_collections: list[str] = []
    missing_collections: list[str] = list(TARGET_COLLECTIONS)

    if connected:
        try:
            existing = set(db.list_collection_names())
            present_collections = [name for name in TARGET_COLLECTIONS if name in existing]
            missing_collections = [name for name in TARGET_COLLECTIONS if name not in existing]
        except PyMongoError:
            present_collections = []
            missing_collections = list(TARGET_COLLECTIONS)

    return {
        "status": "ok" if connected else "degraded",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "database": db_status,
        "database_name": database_name,
        "latency_ms": latency_ms,
        "collections": {
            "ready": len(present_collections),
            "total": len(TARGET_COLLECTIONS),
            "present": present_collections,
            "missing": missing_collections,
        },
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
