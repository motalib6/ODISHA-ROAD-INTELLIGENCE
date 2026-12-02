"""Accident candidate ingestion and human-in-the-loop verification service."""

from datetime import datetime, timezone
from typing import Any, Optional
from uuid import uuid4

from pymongo import DESCENDING
from pymongo.database import Database

from app.core.config import settings
from app.core.exceptions import AppException, ConflictException, NotFoundException
from app.models.domain import IncidentStatus, UserRole
from app.schemas.accident import (
    AccidentCandidateCreate,
    AccidentCandidateOut,
    AccidentOut,
    AccidentVideoAnalysisResponse,
    GPSLocation,
    VerificationActionRequest,
    VerificationHistoryEntry,
)
from app.services.websocket_manager import ws_manager


def _doc_to_accident_out(doc: dict[str, Any]) -> AccidentOut:
    """Convert a MongoDB accident document into an AccidentOut schema."""
    gps_raw = doc.get("gps_location") or {}
    history = [
        VerificationHistoryEntry(**entry) for entry in (doc.get("verification_history") or [])
    ]
    return AccidentOut(
        id=str(doc.get("incident_id") or doc.get("_id")),
        camera_id=doc["camera_id"],
        source=doc["source"],
        is_test_event=bool(doc.get("is_test_event", False)),
        confidence=float(doc["confidence"]),
        video_evidence_ref=doc["video_evidence_ref"],
        gps_location=GPSLocation(**gps_raw),
        junction_name=doc.get("junction_name"),
        severity=doc.get("severity", "high"),
        description=doc.get("description"),
        status=IncidentStatus(doc.get("status", IncidentStatus.PENDING)),
        verification_history=history,
        detected_at=doc["detected_at"],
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

    now = datetime.now(timezone.utc)
    incident_id = f"INC-{uuid4().hex[:8].upper()}"
    doc: dict[str, Any] = {
        "incident_id": incident_id,
        "camera_id": payload.camera_id,
        "source": payload.source,
        "is_test_event": payload.is_test_event,
        "confidence": float(payload.confidence),
        "video_evidence_ref": payload.video_evidence_ref,
        "gps_location": payload.gps_location.model_dump(),
        "junction_name": payload.junction_name,
        "severity": payload.severity,
        "description": payload.description,
        "status": IncidentStatus.PENDING.value,
        "verification_history": [],
        "detected_at": payload.detected_at or now,
        "created_at": now,
        "updated_at": now,
    }
    db["accidents"].insert_one(doc)
    result = _doc_to_accident_out(doc)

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
    query: dict[str, Any] = {}
    if status is not None:
        query["status"] = status.value
    if camera_id:
        query["camera_id"] = camera_id

    cursor = db["accidents"].find(query).sort("detected_at", DESCENDING).limit(max(1, min(limit, 200)))
    return [_doc_to_accident_out(doc) for doc in cursor]


def get_accident(db: Database, incident_id: str) -> AccidentOut:
    """Fetch a single accident candidate by incident_id."""
    doc = db["accidents"].find_one({"incident_id": incident_id})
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
    doc = db["accidents"].find_one({"incident_id": incident_id})
    if not doc:
        raise NotFoundException(f"Accident incident '{incident_id}' not found")

    current_status = doc.get("status", IncidentStatus.PENDING.value)
    if current_status != IncidentStatus.PENDING.value:
        raise ConflictException(
            f"Accident incident '{incident_id}' is already '{current_status}'"
        )

    now = datetime.now(timezone.utc)
    combined_notes = action_req.notes or action_req.reason
    if action_req.notes and action_req.reason and action_req.notes != action_req.reason:
        combined_notes = f"{action_req.reason}: {action_req.notes}"

    actor_role_raw = str(actor.get("role", UserRole.OPERATOR.value)).lower()
    actor_role = UserRole(actor_role_raw) if actor_role_raw in ("admin", "operator") else UserRole.OPERATOR

    history_entry = VerificationHistoryEntry(
        action=target_status,
        actor_id=str(actor.get("id") or actor.get("username") or "unknown"),
        actor_username=str(actor.get("username") or "unknown"),
        actor_role=actor_role,
        notes=combined_notes,
        timestamp=now,
    ).model_dump()

    db["accidents"].update_one(
        {"incident_id": incident_id},
        {
            "$set": {"status": target_status.value, "updated_at": now},
            "$push": {"verification_history": history_entry},
        },
    )

    updated_doc = db["accidents"].find_one({"incident_id": incident_id})
    result = _doc_to_accident_out(updated_doc)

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

    camera_doc = db["cameras"].find_one({"camera_id": camera_id})
    cam_location = (camera_doc or {}).get("location") or {}
    resolved_junction = junction_name or cam_location.get("junction_name")

    if latitude is not None and longitude is not None:
        return (
            GPSLocation(latitude=latitude, longitude=longitude, address=address),
            resolved_junction,
        )

    cam_lat = cam_location.get("latitude", (camera_doc or {}).get("latitude"))
    cam_lon = cam_location.get("longitude", (camera_doc or {}).get("longitude"))
    if cam_lat is not None and cam_lon is not None:
        resolved_address = address or cam_location.get("corridor") or resolved_junction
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
    now = datetime.now(timezone.utc)
    candidate_outputs: list[AccidentCandidateOut] = []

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
            "source": "ai_engine",
            "is_test_event": False,
            "confidence": confidence,
            "video_evidence_ref": evidence_ref,
            "gps_location": gps_coordinates.model_dump(),
            "junction_name": junction_name,
            "severity": "high",
            "description": f"AI candidate: {cand_type} ({', '.join(signals)})" if signals else f"AI candidate: {cand_type}",
            "status": IncidentStatus.PENDING.value,
            "verification_status": "PENDING",
            "verification_history": [],
            "incident_candidate_type": cand_type,
            "signals_triggered": signals,
            "involved_vehicle_ids": list(cand.get("involved_vehicle_ids", [])),
            "frame_window": cand.get("frame_window"),
            "limitations": list(cand.get("limitations", [])),
            "detected_at": detected_at,
            "created_at": now,
            "updated_at": now,
        }
        db["accidents"].insert_one(doc)

        accident_out = _doc_to_accident_out(doc)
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
