"""Vehicle detection, category counts, camera stats, and lane occupancy service."""

from datetime import datetime, timezone
from typing import Any

from pymongo import DESCENDING
from pymongo.database import Database

from app.core.exceptions import NotFoundException
from app.schemas.vehicle import (
    CameraVehicleStats,
    TrafficOccupancyCreate,
    TrafficOccupancyOut,
    VehicleCategoryCounts,
    VehicleDetectionCreate,
    VehicleDetectionOut,
)
from app.services.websocket_manager import ws_manager

_VEHICLE_TYPE_BUCKET: dict[str, str] = {
    "car": "cars",
    "cars": "cars",
    "sedan": "cars",
    "suv": "cars",
    "two_wheeler": "two_wheelers",
    "two_wheelers": "two_wheelers",
    "two-wheeler": "two_wheelers",
    "motorcycle": "two_wheelers",
    "bike": "two_wheelers",
    "scooter": "two_wheelers",
    "bus": "buses",
    "buses": "buses",
    "truck": "trucks",
    "trucks": "trucks",
    "lorry": "trucks",
    "auto": "autos",
    "autos": "autos",
    "auto_rickshaw": "autos",
    "rickshaw": "autos",
    "emergency": "emergency_vehicles",
    "emergency_vehicle": "emergency_vehicles",
    "emergency_vehicles": "emergency_vehicles",
    "ambulance": "emergency_vehicles",
    "fire_truck": "emergency_vehicles",
    "police": "emergency_vehicles",
}

_CATEGORY_FIELDS = ("cars", "two_wheelers", "buses", "trucks", "autos", "emergency_vehicles")


def _normalize_category_counts(
    vehicle_type: str,
    count: int,
    provided: VehicleCategoryCounts | dict[str, Any] | None,
) -> dict[str, int]:
    """Build a normalized category_counts dict from explicit counts or vehicle_type + count."""
    if provided is not None:
        raw = provided.model_dump() if isinstance(provided, VehicleCategoryCounts) else dict(provided)
        counts = {field: int(raw.get(field, 0)) for field in _CATEGORY_FIELDS}
        total = int(raw.get("total", 0))
        counts["total"] = total if total > 0 else sum(counts[field] for field in _CATEGORY_FIELDS)
        return counts

    counts = {field: 0 for field in _CATEGORY_FIELDS}
    bucket = _VEHICLE_TYPE_BUCKET.get(vehicle_type.strip().lower().replace(" ", "_"))
    if bucket:
        counts[bucket] = count
    counts["total"] = count
    return counts


def _to_detection_out(doc: dict[str, Any]) -> VehicleDetectionOut:
    """Convert a MongoDB vehicle detection document into VehicleDetectionOut."""
    cat_raw = doc.get("category_counts")
    return VehicleDetectionOut(
        id=str(doc.get("_id")),
        camera_id=doc["camera_id"],
        junction_name=doc.get("junction_name"),
        corridor=doc.get("corridor"),
        vehicle_type=doc["vehicle_type"],
        count=int(doc.get("count", 0)),
        confidence=float(doc.get("confidence", 0.0)),
        speed_kmh=doc.get("speed_kmh"),
        category_counts=VehicleCategoryCounts(**cat_raw) if cat_raw else None,
        detected_at=doc.get("detected_at") or doc.get("timestamp") or datetime.now(timezone.utc),
        demo_tag=doc.get("demo_tag"),
    )


def _to_occupancy_out(doc: dict[str, Any]) -> TrafficOccupancyOut:
    """Convert a MongoDB occupancy document into TrafficOccupancyOut."""
    return TrafficOccupancyOut(
        id=str(doc.get("_id")),
        camera_id=doc["camera_id"],
        junction_name=doc.get("junction_name"),
        lane_id=doc.get("lane_id"),
        occupancy_percent=float(doc["occupancy_percent"]),
        queue_length_m=doc.get("queue_length_m"),
        recorded_at=doc.get("recorded_at") or doc.get("timestamp") or datetime.now(timezone.utc),
        demo_tag=doc.get("demo_tag"),
    )


def record_detection(db: Database, payload: VehicleDetectionCreate) -> VehicleDetectionOut:
    """Persist a vehicle detection event and enrich location metadata from camera if available."""
    camera = db["cameras"].find_one({"camera_id": payload.camera_id})
    location = (camera or {}).get("location") or {}
    detected_at = payload.detected_at or datetime.now(timezone.utc)
    normalized_counts = _normalize_category_counts(
        payload.vehicle_type,
        payload.count,
        payload.category_counts,
    )

    doc: dict[str, Any] = {
        "camera_id": payload.camera_id,
        "junction_name": payload.junction_name or location.get("junction_name"),
        "corridor": payload.corridor or location.get("corridor"),
        "vehicle_type": payload.vehicle_type,
        "count": payload.count,
        "confidence": payload.confidence,
        "speed_kmh": payload.speed_kmh,
        "category_counts": normalized_counts,
        "detected_at": detected_at,
        "timestamp": detected_at,
        "demo_tag": None,
    }
    result = db["vehicle_detections"].insert_one(doc)
    doc["_id"] = result.inserted_id
    return _to_detection_out(doc)


def list_detections(
    db: Database,
    camera_id: str | None = None,
    vehicle_type: str | None = None,
    corridor: str | None = None,
    limit: int = 100,
    skip: int = 0,
) -> list[VehicleDetectionOut]:
    """List recent vehicle detections with optional camera, type, and corridor filters."""
    query: dict[str, Any] = {}
    if camera_id:
        query["camera_id"] = camera_id
    if vehicle_type:
        query["vehicle_type"] = vehicle_type
    if corridor:
        query["corridor"] = corridor

    cursor = (
        db["vehicle_detections"]
        .find(query)
        .sort("detected_at", DESCENDING)
        .skip(skip)
        .limit(limit)
    )
    return [_to_detection_out(doc) for doc in cursor]


def _aggregate_counts(docs: list[dict[str, Any]]) -> VehicleCategoryCounts:
    """Sum vehicle category counts across a list of detection documents."""
    totals = {field: 0 for field in _CATEGORY_FIELDS}
    overall_total = 0

    for doc in docs:
        cat = doc.get("category_counts")
        if isinstance(cat, dict):
            for field in _CATEGORY_FIELDS:
                totals[field] += int(cat.get(field, 0))
            doc_total = int(cat.get("total", 0))
            overall_total += doc_total if doc_total > 0 else sum(int(cat.get(f, 0)) for f in _CATEGORY_FIELDS)
        else:
            count = int(doc.get("count", 0))
            bucket = _VEHICLE_TYPE_BUCKET.get(str(doc.get("vehicle_type", "")).strip().lower().replace(" ", "_"))
            if bucket:
                totals[bucket] += count
            overall_total += count

    return VehicleCategoryCounts(**totals, total=overall_total)


def get_category_counts(
    db: Database,
    camera_id: str | None = None,
    corridor: str | None = None,
) -> VehicleCategoryCounts:
    """Aggregate vehicle category counts optionally filtered by camera_id or corridor."""
    query: dict[str, Any] = {}
    if camera_id:
        query["camera_id"] = camera_id
    if corridor:
        query["corridor"] = corridor

    docs = list(db["vehicle_detections"].find(query))
    return _aggregate_counts(docs)


def get_camera_vehicle_stats(db: Database, camera_id: str) -> CameraVehicleStats:
    """Compute aggregated vehicle detection stats for a specific camera."""
    camera = db["cameras"].find_one({"camera_id": camera_id})
    docs = list(db["vehicle_detections"].find({"camera_id": camera_id}).sort("detected_at", DESCENDING))
    if not camera and not docs:
        raise NotFoundException(f"Camera '{camera_id}' not found")

    counts = _aggregate_counts(docs)
    speeds = [float(doc["speed_kmh"]) for doc in docs if doc.get("speed_kmh") is not None]
    avg_speed = round(sum(speeds) / len(speeds), 2) if speeds else 0.0
    last_updated = None
    if docs:
        last_updated = docs[0].get("detected_at") or docs[0].get("timestamp")

    location = (camera or {}).get("location") or {}
    return CameraVehicleStats(
        camera_id=camera_id,
        camera_name=(camera or {}).get("name"),
        junction_name=location.get("junction_name") or (docs[0].get("junction_name") if docs else None),
        total_vehicles=counts.total,
        average_speed_kmh=avg_speed,
        category_counts=counts,
        last_updated=last_updated,
    )


def record_occupancy(db: Database, payload: TrafficOccupancyCreate) -> TrafficOccupancyOut:
    """Persist a roadway/lane occupancy measurement."""
    camera = db["cameras"].find_one({"camera_id": payload.camera_id})
    location = (camera or {}).get("location") or {}
    recorded_at = payload.recorded_at or datetime.now(timezone.utc)

    doc: dict[str, Any] = {
        "camera_id": payload.camera_id,
        "junction_name": payload.junction_name or location.get("junction_name"),
        "lane_id": payload.lane_id,
        "occupancy_percent": payload.occupancy_percent,
        "queue_length_m": payload.queue_length_m,
        "recorded_at": recorded_at,
        "timestamp": recorded_at,
        "demo_tag": None,
    }
    result = db["traffic_occupancy"].insert_one(doc)
    doc["_id"] = result.inserted_id
    return _to_occupancy_out(doc)


def list_occupancy(
    db: Database,
    camera_id: str | None = None,
    limit: int = 100,
    skip: int = 0,
) -> list[TrafficOccupancyOut]:
    """List recent lane occupancy measurements."""
    query: dict[str, Any] = {}
    if camera_id:
        query["camera_id"] = camera_id

    cursor = (
        db["traffic_occupancy"]
        .find(query)
        .sort("recorded_at", DESCENDING)
        .skip(skip)
        .limit(limit)
    )
    return [_to_occupancy_out(doc) for doc in cursor]


async def broadcast_vehicle_update(event_type: str, payload: dict[str, Any]) -> None:
    """Broadcast a vehicle telemetry event to WebSocket subscribers on the 'vehicles' channel."""
    await ws_manager.broadcast_event("vehicles", event_type, payload)
