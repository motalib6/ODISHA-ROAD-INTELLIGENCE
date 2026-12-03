"""Accident candidate ingestion and human-in-the-loop verification service."""

from datetime import datetime, timezone
from typing import Any, Optional
from uuid import uuid4

from pymongo import DESCENDING
from pymongo.database import Database

from app.core.config import settings
from app.core.exceptions import AppException, ConflictException, NotFoundException
from app.models.domain import IncidentStatus, UserRole
from app.repositories import AccidentIncidentRepository, CameraRepository
from app.schemas.accident import (
    AccidentCandidateCreate,
    AccidentCandidateOut,
    AccidentOut,
    AccidentVideoAnalysisResponse,
    GPSLocation,
    VerificationActionRequest,
    VerificationHistoryEntry,
)
from app.schemas.common import GeoJSONPoint
from app.services.audit_service import safe_record_audit_log
from app.services.websocket_manager import ws_manager


def _extract_gps_location(doc: dict[str, Any]) -> GPSLocation:
    """Build GPSLocation from either legacy `gps_location` or GeoJSON `location`."""
    gps_raw = doc.get("gps_location")
    if isinstance(gps_raw, dict) and "latitude" in gps_raw and "longitude" in gps_raw:
        return GPSLocation(**gps_raw)

    loc = doc.get("location") or {}
    if isinstance(loc, dict) and loc.get("type") == "Point" and "coordinates" in loc:
        coords = loc["coordinates"]
        return GPSLocation(
            latitude=float(coords[1]),
            longitude=float(coords[0]),
            address=doc.get("junction_name"),
        )
    return GPSLocation(latitude=0.0, longitude=0.0)


def _doc_to_accident_out(doc: dict[str, Any]) -> AccidentOut:
    """Convert a MongoDB accident_incidents or legacy accidents document into AccidentOut."""
    history = [
        VerificationHistoryEntry(**entry) for entry in (doc.get("verification_history") or [])
    ]
    raw_status = doc.get("verification_status") or doc.get("status") or IncidentStatus.PENDING.value
    confidence = doc.get("confidence_score", doc.get("confidence", 0.0))
    evidence_ref = doc.get("evidence_reference") or doc.get("video_evidence_ref") or ""
    detected_at = doc.get("detection_timestamp") or doc.get("detected_at") or doc.get("created_at") or datetime.now(timezone.utc)

    return AccidentOut(
        id=str(doc.get("incident_id") or doc.get("id") or doc.get("_id")),
        camera_id=doc["camera_id"],
        source=doc.get("source", "ai_engine"),
        is_test_event=bool(doc.get("is_test_event", False)),
        confidence=float(confidence),
        video_evidence_ref=str(evidence_ref),
        gps_location=_extract_gps_location(doc),
        junction_name=doc.get("junction_name"),
        severity=doc.get("severity", "high"),
        description=doc.get("description"),
        status=IncidentStatus(str(raw_status).lower()),
        verification_history=history,
        detected_at=detected_at,
        updated_at=doc.get("updated_at"),
    )


async def create_accident_candidate(
    db: Database,
    payload: AccidentCandidateCreate,
) -> AccidentOut:
    """Create an accident candidate ONLY from the AI engine or an explicit test event."""
    if payload.source != "ai_engine" and not payload.is_test_event:
        raise AppException(
            "Accident candidate must originate from 'ai_engine' or have is_test_event=True",
            status_code=400,
            error_code="INVALID_ACCIDENT_SOURCE",
        )

    repo = AccidentIncidentRepository(db)
    now = datetime.now(timezone.utc)
    detected_at = payload.detected_at or now
    incident_id = f"INC-{uuid4().hex[:8].upper()}"
    geo_point = GeoJSONPoint.from_lat_lon(
        latitude=payload.gps_location.latitude,
        longitude=payload.gps_location.longitude,
    ).model_dump()

    doc: dict[str, Any] = {
        "incident_id": incident_id,
        "camera_id": payload.camera_id,
        "location": geo_point,
        "gps_location": payload.gps_location.model_dump(),
        "incident_type": "test_event" if payload.is_test_event else "ai_collision_candidate",
        "source": payload.source,
        "is_test_event": payload.is_test_event,
        "confidence": float(payload.confidence),
        "confidence_score": float(payload.confidence),
        "video_evidence_ref": payload.video_evidence_ref,
        "evidence_reference": payload.video_evidence_ref,
        "junction_name": payload.junction_name,
        "severity": payload.severity,
        "description": payload.description,
        "status": IncidentStatus.PENDING.value,
        "verification_status": IncidentStatus.PENDING.value,
        "verification_history": [],
        "detected_at": detected_at,
        "detection_timestamp": detected_at,
        "created_at": now,
        "updated_at": now,
    }
    dedup_window = 0 if payload.is_test_event else 300
    created = repo.create_incident(doc, dedup_window_seconds=dedup_window, raise_on_duplicate=True)
    db["accidents"].update_one({"incident_id": created["incident_id"]}, {"$setOnInsert": doc}, upsert=True)
    result = _doc_to_accident_out(created)

    await ws_manager.broadcast_event(
        channel="accidents",
        event_type="accident.detected",
        payload=result.model_dump(mode="json"),
    )
    return result


def list_accidents(
    db: Database,
    status: Optional[IncidentStatus] = None,
    camera_id: Optional[str] = None,
    limit: int = 50,
) -> list[AccidentOut]:
    """List accident candidates filtered by status and/or camera_id."""
    repo = AccidentIncidentRepository(db)
    query: dict[str, Any] = {}
    if status is not None:
        query["$or"] = [{"verification_status": status.value}, {"status": status.value}]
    if camera_id:
        query["camera_id"] = camera_id

    safe_limit = max(1, min(limit, 200))
    docs = repo.find_many(query, sort=[("detection_timestamp", DESCENDING)], limit=safe_limit)
    if not docs:
        legacy_query: dict[str, Any] = {}
        if status is not None:
            legacy_query["status"] = status.value
        if camera_id:
            legacy_query["camera_id"] = camera_id
        docs = list(db["accidents"].find(legacy_query).sort("detected_at", DESCENDING).limit(safe_limit))
    return [_doc_to_accident_out(doc) for doc in docs]


def get_accident(db: Database, incident_id: str) -> AccidentOut:
    """Fetch a single accident candidate by incident_id."""
    repo = AccidentIncidentRepository(db)
    doc = repo.find_by_incident_id(incident_id) or db["accidents"].find_one({"incident_id": incident_id})
    if not doc:
        raise NotFoundException(f"Accident incident '{incident_id}' not found")
    return _doc_to_accident_out(doc)


async def _apply_verification_action(
    db: Database,
    incident_id: str,
    target_status: IncidentStatus,
    action_req: VerificationActionRequest,
    actor: dict[str, Any],
) -> AccidentOut:
    """Transition a pending accident candidate to verified or rejected with audit trail."""
    repo = AccidentIncidentRepository(db)
    doc = repo.find_by_incident_id(incident_id)
    use_legacy = False
    if not doc:
        doc = db["accidents"].find_one({"incident_id": incident_id})
        use_legacy = doc is not None
    if not doc:
        raise NotFoundException(f"Accident incident '{incident_id}' not found")

    current_status = doc.get("verification_status") or doc.get("status") or IncidentStatus.PENDING.value
    if str(current_status).lower() != IncidentStatus.PENDING.value:
        raise ConflictException(
            f"Accident incident '{incident_id}' is already '{current_status}'"
        )

    now = datetime.now(timezone.utc)
    combined_notes = action_req.notes or action_req.reason
    if action_req.notes and action_req.reason and action_req.notes != action_req.reason:
        combined_notes = f"{action_req.reason}: {action_req.notes}"

    actor_role_raw = str(actor.get("role", UserRole.OPERATOR.value)).lower()
    actor_role = UserRole(actor_role_raw) if actor_role_raw in ("admin", "operator") else UserRole.OPERATOR
    actor_username = str(actor.get("username") or "unknown")

    history_entry = VerificationHistoryEntry(
        action=target_status,
        actor_id=str(actor.get("id") or actor_username),
        actor_username=actor_username,
        actor_role=actor_role,
        notes=combined_notes,
        timestamp=now,
    ).model_dump()

    if use_legacy:
        db["accidents"].update_one(
            {"incident_id": incident_id},
            {
                "$set": {
                    "status": target_status.value,
                    "verification_status": target_status.value,
                    "updated_at": now,
                },
                "$push": {"verification_history": history_entry},
            },
        )
        updated_doc = db["accidents"].find_one({"incident_id": incident_id})
    else:
        rejection_reason = combined_notes if target_status == IncidentStatus.REJECTED else None
        repo.update_verification(
            incident_id=incident_id,
            verification_status=target_status,
            verified_by=actor_username,
            rejection_reason=rejection_reason,
        )
        updated_doc = repo.update_one(
            {"incident_id": incident_id},
            {
                "$set": {"status": target_status.value},
                "$push": {"verification_history": history_entry},
            },
        )
        db["accidents"].update_one(
            {"incident_id": incident_id},
            {
                "$set": {
                    "status": target_status.value,
                    "verification_status": target_status.value,
                    "updated_at": now,
                },
                "$push": {"verification_history": history_entry},
            },
        )

    assert updated_doc is not None
    result = _doc_to_accident_out(updated_doc)

    safe_record_audit_log(
        db,
        action=f"accident.{target_status.value}",
        resource_type="accident_incident",
        resource_id=incident_id,
        actor=actor,
        details={
            "camera_id": result.camera_id,
            "status": target_status.value,
            "notes": combined_notes,
        },
    )

    await ws_manager.broadcast_event(
        channel="accidents",
        event_type=f"accident.{target_status.value}",
        payload=result.model_dump(mode="json"),
    )
    return result


async def verify_accident(
    db: Database,
    incident_id: str,
    action_req: VerificationActionRequest,
    actor: dict[str, Any],
) -> AccidentOut:
    """Verify a pending accident candidate."""
    return await _apply_verification_action(
        db=db,
        incident_id=incident_id,
        target_status=IncidentStatus.VERIFIED,
        action_req=action_req,
        actor=actor,
    )


async def reject_accident(
    db: Database,
    incident_id: str,
    action_req: VerificationActionRequest,
    actor: dict[str, Any],
) -> AccidentOut:
    """Reject a pending accident candidate."""
    return await _apply_verification_action(
        db=db,
        incident_id=incident_id,
        target_status=IncidentStatus.REJECTED,
        action_req=action_req,
        actor=actor,
    )


def _parse_candidate_timestamp(raw_ts: Any) -> datetime:
    """Parse an ISO-8601 timestamp string or datetime into UTC datetime."""
    if isinstance(raw_ts, datetime):
        return raw_ts if raw_ts.tzinfo is not None else raw_ts.replace(tzinfo=timezone.utc)
    if isinstance(raw_ts, str):
        try:
            parsed = datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
            return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    return datetime.now(timezone.utc)


def resolve_camera_gps(
    db: Database,
    camera_id: str,
    latitude: float | None = None,
    longitude: float | None = None,
    address: str | None = None,
    junction_name: str | None = None,
) -> tuple[GPSLocation, str | None]:
    """Resolve GPS coordinates from explicit params or registered camera metadata."""
    if (latitude is None) != (longitude is None):
        raise AppException(
            message="Both latitude and longitude must be provided together",
            status_code=400,
            error_code="INVALID_GPS_COORDINATES",
        )

    cam_repo = CameraRepository(db)
    camera_doc = cam_repo.find_by_camera_id(camera_id)
    cam_location = (camera_doc or {}).get("location") or {}

    if isinstance(cam_location, dict) and cam_location.get("type") == "Point" and "coordinates" in cam_location:
        cam_lon = cam_location["coordinates"][0]
        cam_lat = cam_location["coordinates"][1]
        resolved_junction = junction_name or (camera_doc or {}).get("junction_name")
        resolved_corridor = (camera_doc or {}).get("corridor")
    else:
        cam_lat = cam_location.get("latitude", (camera_doc or {}).get("latitude"))
        cam_lon = cam_location.get("longitude", (camera_doc or {}).get("longitude"))
        resolved_junction = junction_name or cam_location.get("junction_name") or (camera_doc or {}).get("junction_name")
        resolved_corridor = cam_location.get("corridor") or (camera_doc or {}).get("corridor")

    if latitude is not None and longitude is not None:
        return (
            GPSLocation(latitude=latitude, longitude=longitude, address=address),
            resolved_junction,
        )

    if cam_lat is not None and cam_lon is not None:
        resolved_address = address or resolved_corridor or resolved_junction
        return (
            GPSLocation(latitude=float(cam_lat), longitude=float(cam_lon), address=resolved_address),
            resolved_junction,
        )

    raise AppException(
        message=(
            f"GPS coordinates could not be resolved for camera '{camera_id}'. "
            "Provide latitude/longitude parameters or register the camera first."
        ),
        status_code=400,
        error_code="MISSING_GPS_COORDINATES",
    )


async def persist_video_accident_candidates(
    db: Database,
    analysis_result: dict[str, Any],
    gps_coordinates: GPSLocation,
    junction_name: str | None = None,
) -> AccidentVideoAnalysisResponse:
    """Persist AI-detected accident candidates as PENDING and broadcast for human verification."""
    repo = AccidentIncidentRepository(db)
    now = datetime.now(timezone.utc)
    candidate_outputs: list[AccidentCandidateOut] = []
    geo_point = GeoJSONPoint.from_lat_lon(
        latitude=gps_coordinates.latitude,
        longitude=gps_coordinates.longitude,
    ).model_dump()

    for cand in analysis_result.get("candidates", []):
        incident_id = str(cand["incident_id"])
        evidence_ref = str(cand["evidence_reference"])
        evidence_url = f"{settings.API_V1_PREFIX}/accidents/evidence/{evidence_ref}"
        detected_at = _parse_candidate_timestamp(cand.get("timestamp"))
        signals = list(cand.get("signals_triggered", []))
        cand_type = str(cand["incident_candidate_type"])
        confidence = float(cand["confidence_score"])

        doc: dict[str, Any] = {
            "incident_id": incident_id,
            "camera_id": str(cand.get("camera_id") or analysis_result["camera_id"]),
            "location": geo_point,
            "gps_location": gps_coordinates.model_dump(),
            "incident_type": cand_type,
            "source": "ai_engine",
            "is_test_event": False,
            "confidence": confidence,
            "confidence_score": confidence,
            "video_evidence_ref": evidence_ref,
            "evidence_reference": evidence_ref,
            "junction_name": junction_name,
            "severity": "high",
            "description": f"AI candidate: {cand_type} ({', '.join(signals)})" if signals else f"AI candidate: {cand_type}",
            "status": IncidentStatus.PENDING.value,
            "verification_status": IncidentStatus.PENDING.value,
            "verification_history": [],
            "incident_candidate_type": cand_type,
            "signals_triggered": signals,
            "involved_vehicle_ids": list(cand.get("involved_vehicle_ids", [])),
            "frame_window": cand.get("frame_window"),
            "limitations": list(cand.get("limitations", [])),
            "detected_at": detected_at,
            "detection_timestamp": detected_at,
            "created_at": now,
            "updated_at": now,
        }
        created = repo.create_incident(doc, dedup_window_seconds=0, raise_on_duplicate=False)
        db["accidents"].update_one({"incident_id": incident_id}, {"$setOnInsert": doc}, upsert=True)

        accident_out = _doc_to_accident_out(created)
        await ws_manager.broadcast_event(
            channel="accidents",
            event_type="accident.detected",
            payload=accident_out.model_dump(mode="json"),
        )

        candidate_outputs.append(
            AccidentCandidateOut(
                incident_id=incident_id,
                camera_id=doc["camera_id"],
                timestamp=cand.get("timestamp") or detected_at,
                incident_candidate_type=cand_type,
                confidence_score=confidence,
                evidence_reference=evidence_ref,
                evidence_url=evidence_url,
                gps_coordinates=gps_coordinates,
                verification_status="PENDING",
                signals_triggered=signals,
                involved_vehicle_ids=doc["involved_vehicle_ids"],
                frame_window=doc["frame_window"],
                limitations=doc["limitations"],
            )
        )

    return AccidentVideoAnalysisResponse(
        camera_id=str(analysis_result["camera_id"]),
        total_frames=int(analysis_result.get("total_frames", 0)),
        processed_frames=int(analysis_result.get("processed_frames", 0)),
        fps=float(analysis_result.get("fps", 0.0)),
        device_requested=str(analysis_result.get("device_requested", "cpu")),
        device_used=str(analysis_result.get("device_used", "cpu")),
        gpu_fallback_warning=analysis_result.get("gpu_fallback_warning"),
        candidates_detected=len(candidate_outputs),
        candidates=candidate_outputs,
        verification_required=True,
        limitations_summary=str(analysis_result.get("limitations_summary", "")),
    )
