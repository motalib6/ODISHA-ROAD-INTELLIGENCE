"""Camera registry, filtering, location, and operational status service."""

from datetime import datetime, timezone
from typing import Any

from pymongo import ASCENDING, ReturnDocument
from pymongo.database import Database

from app.core.exceptions import ConflictException, NotFoundException
from app.models.domain import CameraStatus
from app.schemas.camera import CameraCreate, CameraLocation, CameraOut, CameraStatusUpdate, CameraUpdate


def _to_camera_out(doc: dict[str, Any]) -> CameraOut:
    """Convert a MongoDB camera document into a CameraOut schema."""
    return CameraOut(
        id=str(doc.get("_id") or doc["camera_id"]),
        camera_id=doc["camera_id"],
        name=doc["name"],
        location=CameraLocation(**doc["location"]),
        stream_url=doc.get("stream_url"),
        status=CameraStatus(str(doc.get("status", CameraStatus.ONLINE.value)).lower()),
        fps=int(doc.get("fps", 30)),
        resolution=str(doc.get("resolution", "1920x1080")),
        ai_enabled=bool(doc.get("ai_enabled", True)),
        tags=list(doc.get("tags", [])),
        demo_tag=doc.get("demo_tag"),
        last_heartbeat=doc.get("last_heartbeat"),
        created_at=doc.get("created_at") or datetime.now(timezone.utc),
        updated_at=doc.get("updated_at"),
    )


def register_camera(db: Database, payload: CameraCreate) -> CameraOut:
    """Register a new AI roadside camera node."""
    if db["cameras"].find_one({"camera_id": payload.camera_id}):
        raise ConflictException(f"Camera '{payload.camera_id}' is already registered")

    now = datetime.now(timezone.utc)
    location_data = payload.location.model_dump()
    doc: dict[str, Any] = {
        "camera_id": payload.camera_id,
        "name": payload.name,
        "location": location_data,
        "corridor": location_data["corridor"],
        "stream_url": payload.stream_url,
        "status": payload.status.value,
        "fps": payload.fps,
        "resolution": payload.resolution,
        "ai_enabled": payload.ai_enabled,
        "tags": list(payload.tags),
        "demo_tag": None,
        "last_heartbeat": now if payload.status == CameraStatus.ONLINE else None,
        "created_at": now,
        "updated_at": now,
    }
    result = db["cameras"].insert_one(doc)
    doc["_id"] = result.inserted_id
    return _to_camera_out(doc)


def list_cameras(
    db: Database,
    status: CameraStatus | None = None,
    corridor: str | None = None,
    city: str | None = None,
    ai_enabled: bool | None = None,
    search: str | None = None,
    limit: int = 100,
    skip: int = 0,
) -> list[CameraOut]:
    """List registered cameras with optional status, corridor, city, and text filters."""
    query: dict[str, Any] = {}
    if status is not None:
        query["status"] = status.value
    if corridor:
        query["$or"] = [{"location.corridor": corridor}, {"corridor": corridor}]
    if city:
        query["location.city"] = city
    if ai_enabled is not None:
        query["ai_enabled"] = ai_enabled
    if search:
        regex = {"$regex": search, "$options": "i"}
        search_clause = [
            {"camera_id": regex},
            {"name": regex},
            {"location.junction_name": regex},
            {"location.corridor": regex},
        ]
        if "$or" in query:
            query = {"$and": [query, {"$or": search_clause}]}
        else:
            query["$or"] = search_clause

    cursor = db["cameras"].find(query).sort("camera_id", ASCENDING).skip(skip).limit(limit)
    return [_to_camera_out(doc) for doc in cursor]


def get_camera(db: Database, camera_id: str) -> CameraOut:
    """Fetch a single camera by its camera_id."""
    doc = db["cameras"].find_one({"camera_id": camera_id})
    if not doc:
        raise NotFoundException(f"Camera '{camera_id}' not found")
    return _to_camera_out(doc)


def update_camera(db: Database, camera_id: str, payload: CameraUpdate) -> CameraOut:
    """Partially update an existing camera configuration or location."""
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return get_camera(db, camera_id)

    if "location" in updates and updates["location"] is not None:
        updates["corridor"] = updates["location"]["corridor"]
    if "status" in updates and updates["status"] is not None:
        status_val = updates["status"].value if isinstance(updates["status"], CameraStatus) else str(updates["status"])
        updates["status"] = status_val
        if status_val == CameraStatus.ONLINE.value:
            updates["last_heartbeat"] = datetime.now(timezone.utc)

    updates["updated_at"] = datetime.now(timezone.utc)

    updated = db["cameras"].find_one_and_update(
        {"camera_id": camera_id},
        {"$set": updates},
        return_document=ReturnDocument.AFTER,
    )
    if not updated:
        raise NotFoundException(f"Camera '{camera_id}' not found")
    return _to_camera_out(updated)


def update_camera_status(db: Database, camera_id: str, payload: CameraStatusUpdate) -> CameraOut:
    """Update a camera's operational status and optional reason."""
    now = datetime.now(timezone.utc)
    updates: dict[str, Any] = {
        "status": payload.status.value,
        "updated_at": now,
    }
    if payload.reason is not None:
        updates["status_reason"] = payload.reason
    if payload.status == CameraStatus.ONLINE:
        updates["last_heartbeat"] = now

    updated = db["cameras"].find_one_and_update(
        {"camera_id": camera_id},
        {"$set": updates},
        return_document=ReturnDocument.AFTER,
    )
    if not updated:
        raise NotFoundException(f"Camera '{camera_id}' not found")
    return _to_camera_out(updated)
