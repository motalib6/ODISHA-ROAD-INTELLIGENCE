"""Camera registry, filtering, location, and operational status service."""

from datetime import datetime, timezone
from typing import Any

from pymongo import ASCENDING
from pymongo.database import Database

from app.core.exceptions import ConflictException, NotFoundException
from app.models.domain import CameraStatus
from app.repositories import CameraRepository
from app.schemas.camera import CameraCreate, CameraLocation, CameraOut, CameraStatusUpdate, CameraUpdate
from app.schemas.common import GeoJSONPoint
from app.services.audit_service import safe_record_audit_log


def _extract_camera_location(doc: dict[str, Any]) -> tuple[CameraLocation, GeoJSONPoint]:
    """Build backward-compatible CameraLocation and GeoJSONPoint from either storage shape."""
    raw_loc = doc.get("location") or {}
    if isinstance(raw_loc, dict) and raw_loc.get("type") == "Point" and "coordinates" in raw_loc:
        coords = raw_loc["coordinates"]
        lon = float(coords[0])
        lat = float(coords[1])
        cam_loc = CameraLocation(
            latitude=lat,
            longitude=lon,
            junction_name=str(doc.get("junction_name") or doc.get("name") or doc["camera_id"]),
            corridor=str(doc.get("corridor") or "NH-16 Bhubaneswar-Cuttack"),
            city=str(doc.get("city") or "Bhubaneswar"),
            district=str(doc.get("district") or "Khordha"),
        )
        geo = GeoJSONPoint(type="Point", coordinates=[lon, lat])
        return cam_loc, geo

    cam_loc = CameraLocation(**raw_loc)
    return cam_loc, cam_loc.to_geojson()


def _to_camera_out(doc: dict[str, Any]) -> CameraOut:
    """Convert a MongoDB camera document into a CameraOut schema."""
    cam_loc, geo_loc = _extract_camera_location(doc)
    return CameraOut(
        id=str(doc.get("id") or doc.get("_id") or doc["camera_id"]),
        camera_id=doc["camera_id"],
        name=doc["name"],
        location=cam_loc,
        geo_location=geo_loc,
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


def register_camera(
    db: Database,
    payload: CameraCreate,
    actor: dict[str, Any] | None = None,
) -> CameraOut:
    """Register a new AI roadside camera node."""
    repo = CameraRepository(db)
    if repo.find_by_camera_id(payload.camera_id):
        raise ConflictException(f"Camera '{payload.camera_id}' is already registered")

    now = datetime.now(timezone.utc)
    loc = payload.location
    doc: dict[str, Any] = {
        "camera_id": payload.camera_id,
        "name": payload.name,
        "location": loc.to_geojson().model_dump(),
        "junction_name": loc.junction_name,
        "corridor": loc.corridor,
        "city": loc.city,
        "district": loc.district,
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
    created = repo.insert_one(doc)
    camera_out = _to_camera_out(created)

    safe_record_audit_log(
        db,
        action="camera.register",
        resource_type="camera",
        resource_id=camera_out.camera_id,
        actor=actor,
        details={"corridor": loc.corridor, "status": camera_out.status.value},
    )
    return camera_out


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
    repo = CameraRepository(db)
    status_val = status.value if status is not None else None

    if not search and not city:
        docs = repo.list_cameras(
            status=status_val,
            corridor=corridor,
            ai_enabled=ai_enabled,
            skip=skip,
            limit=limit,
        )
        return [_to_camera_out(doc) for doc in docs]

    query: dict[str, Any] = {}
    if status_val is not None:
        query["status"] = status_val
    if corridor:
        query["$or"] = [{"location.corridor": corridor}, {"corridor": corridor}]
    if city:
        city_clause = [{"city": city}, {"location.city": city}]
        if "$or" in query:
            query = {"$and": [query, {"$or": city_clause}]}
        else:
            query["$or"] = city_clause
    if ai_enabled is not None:
        query["ai_enabled"] = ai_enabled
    if search:
        regex = {"$regex": search, "$options": "i"}
        search_clause = [
            {"camera_id": regex},
            {"name": regex},
            {"junction_name": regex},
            {"corridor": regex},
            {"location.junction_name": regex},
            {"location.corridor": regex},
        ]
        if "$or" in query or "$and" in query:
            query = {"$and": [query, {"$or": search_clause}]}
        else:
            query["$or"] = search_clause

    docs = repo.find_many(query, sort=[("camera_id", ASCENDING)], skip=skip, limit=limit)
    return [_to_camera_out(doc) for doc in docs]


def get_camera(db: Database, camera_id: str) -> CameraOut:
    """Fetch a single camera by its camera_id."""
    repo = CameraRepository(db)
    doc = repo.find_by_camera_id(camera_id)
    if not doc:
        raise NotFoundException(f"Camera '{camera_id}' not found")
    return _to_camera_out(doc)


def update_camera(
    db: Database,
    camera_id: str,
    payload: CameraUpdate,
    actor: dict[str, Any] | None = None,
) -> CameraOut:
    """Partially update an existing camera configuration or location."""
    repo = CameraRepository(db)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return get_camera(db, camera_id)

    if "location" in updates and updates["location"] is not None:
        loc_obj = payload.location
        assert loc_obj is not None
        updates["location"] = loc_obj.to_geojson().model_dump()
        updates["junction_name"] = loc_obj.junction_name
        updates["corridor"] = loc_obj.corridor
        updates["city"] = loc_obj.city
        updates["district"] = loc_obj.district

    if "status" in updates and updates["status"] is not None:
        status_val = updates["status"].value if isinstance(updates["status"], CameraStatus) else str(updates["status"])
        updates["status"] = status_val
        if status_val == CameraStatus.ONLINE.value:
            updates["last_heartbeat"] = datetime.now(timezone.utc)

    updated = repo.update_by_camera_id(camera_id, updates)
    if not updated:
        raise NotFoundException(f"Camera '{camera_id}' not found")

    camera_out = _to_camera_out(updated)
    safe_record_audit_log(
        db,
        action="camera.update",
        resource_type="camera",
        resource_id=camera_id,
        actor=actor,
        details={"updated_fields": sorted(updates.keys())},
    )
    return camera_out


def update_camera_status(
    db: Database,
    camera_id: str,
    payload: CameraStatusUpdate,
    actor: dict[str, Any] | None = None,
) -> CameraOut:
    """Update a camera's operational status and optional reason."""
    repo = CameraRepository(db)
    now = datetime.now(timezone.utc)
    updates: dict[str, Any] = {
        "status": payload.status.value,
    }
    if payload.reason is not None:
        updates["status_reason"] = payload.reason
    if payload.status == CameraStatus.ONLINE:
        updates["last_heartbeat"] = now

    updated = repo.update_by_camera_id(camera_id, updates)
    if not updated:
        raise NotFoundException(f"Camera '{camera_id}' not found")

    camera_out = _to_camera_out(updated)
    safe_record_audit_log(
        db,
        action="camera.status_update",
        resource_type="camera",
        resource_id=camera_id,
        actor=actor,
        details={"status": payload.status.value, "reason": payload.reason},
    )
    return camera_out
