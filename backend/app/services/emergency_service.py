"""Simulated 108/112 emergency notification and dispatch handoff service."""

from datetime import datetime, timezone
from typing import Any, Optional
from uuid import uuid4

from pymongo import DESCENDING
from pymongo.database import Database

from app.core.exceptions import AppException, ConflictException, NotFoundException
from app.models.domain import DEFAULT_SIMULATION_NOTICE, EmergencyStatus, IncidentStatus
from app.repositories import AccidentIncidentRepository, EmergencyEventRepository
from app.schemas.emergency import (
    EmergencyHandoffRequest,
    EmergencyPrepareRequest,
    EmergencyRecordOut,
    EmergencyStatusUpdate,
)
from app.services.audit_service import safe_record_audit_log
from app.services.websocket_manager import ws_manager


def _doc_to_emergency_out(doc: dict[str, Any]) -> EmergencyRecordOut:
    """Convert a MongoDB emergency_events or legacy emergency_records document into EmergencyRecordOut."""
    raw_status = doc.get("response_status") or doc.get("status") or EmergencyStatus.PREPARED.value
    return EmergencyRecordOut(
        id=str(doc.get("emergency_id") or doc.get("event_id") or doc.get("id") or doc.get("_id")),
        incident_id=doc["incident_id"],
        camera_id=doc.get("camera_id"),
        junction_name=doc.get("junction_name"),
        service_type=doc.get("service_type") or doc.get("handoff_type") or "108/112",
        priority=doc.get("priority", "critical"),
        status=EmergencyStatus(str(raw_status).lower()),
        unit_assigned=doc.get("unit_assigned") or doc.get("dispatch_unit"),
        notes=doc.get("notes"),
        simulated=True,
        simulation_notice=doc.get("simulation_notice") or DEFAULT_SIMULATION_NOTICE,
        created_at=doc.get("created_at") or datetime.now(timezone.utc),
        updated_at=doc.get("updated_at"),
    )


def _get_verified_incident(db: Database, incident_id: str) -> dict[str, Any]:
    """Ensure the referenced accident incident exists and has been verified."""
    inc_repo = AccidentIncidentRepository(db)
    incident = inc_repo.find_by_incident_id(incident_id) or db["accidents"].find_one({"incident_id": incident_id})
    if not incident:
        raise NotFoundException(f"Accident incident '{incident_id}' not found")
    current_status = incident.get("verification_status") or incident.get("status")
    if str(current_status).lower() != IncidentStatus.VERIFIED.value:
        raise AppException(
            f"Incident '{incident_id}' must be verified before emergency handoff (current status: {current_status})",
            status_code=400,
            error_code="INCIDENT_NOT_VERIFIED",
        )
    return incident


def get_emergency_queue(
    db: Database,
    status: Optional[EmergencyStatus] = None,
    limit: int = 50,
) -> list[EmergencyRecordOut]:
    """Retrieve simulated emergency handoff queue."""
    repo = EmergencyEventRepository(db)
    safe_limit = max(1, min(limit, 200))
    docs = repo.list_events(
        response_status=status.value if status is not None else None,
        limit=safe_limit,
    )
    if not docs:
        legacy_query: dict[str, Any] = {}
        if status is not None:
            legacy_query["status"] = status.value
        docs = list(db["emergency_records"].find(legacy_query).sort("created_at", DESCENDING).limit(safe_limit))
    return [_doc_to_emergency_out(doc) for doc in docs]


async def prepare_emergency(
    db: Database,
    payload: EmergencyPrepareRequest,
    actor: dict[str, Any],
) -> EmergencyRecordOut:
    """Prepare a simulated 108/112 emergency record from a verified incident."""
    repo = EmergencyEventRepository(db)
    incident = _get_verified_incident(db, payload.incident_id)

    existing = repo.find_by_incident_id(payload.incident_id) or db["emergency_records"].find_one({"incident_id": payload.incident_id})
    if existing:
        raise ConflictException(
            f"Emergency record already exists for incident '{payload.incident_id}'"
        )

    now = datetime.now(timezone.utc)
    emergency_id = f"EMG-{uuid4().hex[:8].upper()}"
    doc: dict[str, Any] = {
        "event_id": emergency_id,
        "emergency_id": emergency_id,
        "incident_id": payload.incident_id,
        "camera_id": incident.get("camera_id"),
        "junction_name": incident.get("junction_name"),
        "service_type": payload.service_type,
        "handoff_type": f"{payload.service_type}_simulated",
        "priority": payload.priority,
        "notification_status": "pending",
        "response_status": EmergencyStatus.PREPARED.value,
        "status": EmergencyStatus.PREPARED.value,
        "dispatch_unit": None,
        "unit_assigned": None,
        "notes": payload.notes,
        "simulated": True,
        "simulation_notice": DEFAULT_SIMULATION_NOTICE,
        "prepared_by": actor.get("username"),
        "created_at": now,
        "updated_at": now,
    }
    created = repo.create_event(doc)
    result = _doc_to_emergency_out(created)

    safe_record_audit_log(
        db,
        action="emergency.prepare",
        resource_type="emergency_event",
        resource_id=emergency_id,
        actor=actor,
        details={"incident_id": payload.incident_id, "service_type": payload.service_type},
    )

    await ws_manager.broadcast_event(
        channel="emergency",
        event_type="emergency.prepared",
        payload=result.model_dump(mode="json"),
    )
    return result


async def dispatch_emergency(
    db: Database,
    payload: EmergencyHandoffRequest,
    actor: dict[str, Any],
) -> EmergencyRecordOut:
    """Trigger a SIMULATED 108/112 emergency dispatch handoff."""
    if not payload.emergency_id and not payload.incident_id:
        raise AppException(
            "Either emergency_id or incident_id must be provided for simulated dispatch",
            status_code=400,
            error_code="MISSING_EMERGENCY_REFERENCE",
        )

    repo = EmergencyEventRepository(db)
    doc: Optional[dict[str, Any]] = None
    if payload.emergency_id:
        doc = repo.find_one({"$or": [{"emergency_id": payload.emergency_id}, {"event_id": payload.emergency_id}]})
        if not doc:
            doc = db["emergency_records"].find_one({"emergency_id": payload.emergency_id})
        if not doc:
            raise NotFoundException(f"Emergency record '{payload.emergency_id}' not found")
    elif payload.incident_id:
        doc = repo.find_by_incident_id(payload.incident_id) or db["emergency_records"].find_one({"incident_id": payload.incident_id})

    now = datetime.now(timezone.utc)
    unit_assigned = payload.unit_assigned or f"SIM-{payload.service_code.upper()}-UNIT-01"

    if doc is None:
        assert payload.incident_id is not None
        incident = _get_verified_incident(db, payload.incident_id)
        emergency_id = f"EMG-{uuid4().hex[:8].upper()}"
        new_doc: dict[str, Any] = {
            "event_id": emergency_id,
            "emergency_id": emergency_id,
            "incident_id": payload.incident_id,
            "camera_id": incident.get("camera_id"),
            "junction_name": incident.get("junction_name"),
            "service_type": payload.service_code,
            "handoff_type": f"{payload.service_code}_simulated",
            "priority": "critical",
            "notification_status": "sent",
            "response_status": EmergencyStatus.DISPATCHED_SIMULATED.value,
            "status": EmergencyStatus.DISPATCHED_SIMULATED.value,
            "dispatch_unit": unit_assigned,
            "unit_assigned": unit_assigned,
            "notes": payload.notes,
            "simulated": True,
            "simulation_notice": DEFAULT_SIMULATION_NOTICE,
            "dispatched_by": actor.get("username"),
            "created_at": now,
            "updated_at": now,
        }
        updated_doc = repo.create_event(new_doc)
    else:
        emergency_id = str(doc.get("emergency_id") or doc.get("event_id") or doc.get("id"))
        updated_doc = repo.update_one(
            {"incident_id": doc["incident_id"]},
            {
                "$set": {
                    "service_type": payload.service_code,
                    "handoff_type": f"{payload.service_code}_simulated",
                    "notification_status": "sent",
                    "response_status": EmergencyStatus.DISPATCHED_SIMULATED.value,
                    "status": EmergencyStatus.DISPATCHED_SIMULATED.value,
                    "dispatch_unit": unit_assigned,
                    "unit_assigned": unit_assigned,
                    "notes": payload.notes if payload.notes is not None else doc.get("notes"),
                    "simulated": True,
                    "simulation_notice": DEFAULT_SIMULATION_NOTICE,
                    "dispatched_by": actor.get("username"),
                }
            },
        )
        if not updated_doc:
            db["emergency_records"].update_one(
                {"emergency_id": emergency_id},
                {
                    "$set": {
                        "service_type": payload.service_code,
                        "status": EmergencyStatus.DISPATCHED_SIMULATED.value,
                        "unit_assigned": unit_assigned,
                        "notes": payload.notes if payload.notes is not None else doc.get("notes"),
                        "simulated": True,
                        "simulation_notice": DEFAULT_SIMULATION_NOTICE,
                        "dispatched_by": actor.get("username"),
                        "updated_at": now,
                    }
                },
            )
            updated_doc = db["emergency_records"].find_one({"emergency_id": emergency_id})

    assert updated_doc is not None
    result = _doc_to_emergency_out(updated_doc)

    safe_record_audit_log(
        db,
        action="emergency.dispatch_simulated",
        resource_type="emergency_event",
        resource_id=result.id,
        actor=actor,
        details={
            "incident_id": result.incident_id,
            "service_code": payload.service_code,
            "unit_assigned": unit_assigned,
        },
    )

    await ws_manager.broadcast_event(
        channel="emergency",
        event_type="emergency.dispatched_simulated",
        payload=result.model_dump(mode="json"),
    )
    return result


async def update_emergency_status(
    db: Database,
    emergency_id: str,
    payload: EmergencyStatusUpdate,
    actor: dict[str, Any],
) -> EmergencyRecordOut:
    """Update the response status of a simulated emergency handoff record."""
    repo = EmergencyEventRepository(db)
    doc = repo.find_one({"$or": [{"emergency_id": emergency_id}, {"event_id": emergency_id}]})
    use_legacy = False
    if not doc:
        doc = db["emergency_records"].find_one({"emergency_id": emergency_id})
        use_legacy = doc is not None
    if not doc:
        raise NotFoundException(f"Emergency record '{emergency_id}' not found")

    now = datetime.now(timezone.utc)
    if use_legacy:
        update_fields: dict[str, Any] = {
            "status": payload.status.value,
            "simulated": True,
            "simulation_notice": DEFAULT_SIMULATION_NOTICE,
            "updated_by": actor.get("username"),
            "updated_at": now,
        }
        if payload.notes is not None:
            update_fields["notes"] = payload.notes
        db["emergency_records"].update_one({"emergency_id": emergency_id}, {"$set": update_fields})
        updated_doc = db["emergency_records"].find_one({"emergency_id": emergency_id})
    else:
        acknowledged_at = now if payload.status.value == "acknowledged" else None
        resolved_at = now if payload.status == EmergencyStatus.RESOLVED else None
        updated_doc = repo.update_status(
            incident_id=doc["incident_id"],
            response_status=payload.status.value,
            acknowledged_at=acknowledged_at,
            resolved_at=resolved_at,
            notes=payload.notes,
        )
        if updated_doc is not None:
            repo.update_one(
                {"incident_id": doc["incident_id"]},
                {"$set": {"status": payload.status.value, "updated_by": actor.get("username")}},
            )
            updated_doc = repo.find_by_incident_id(doc["incident_id"])

    assert updated_doc is not None
    result = _doc_to_emergency_out(updated_doc)

    safe_record_audit_log(
        db,
        action="emergency.status_update",
        resource_type="emergency_event",
        resource_id=emergency_id,
        actor=actor,
        details={"status": payload.status.value, "incident_id": result.incident_id},
    )

    await ws_manager.broadcast_event(
        channel="emergency",
        event_type="emergency.status_updated",
        payload=result.model_dump(mode="json"),
    )
    return result
