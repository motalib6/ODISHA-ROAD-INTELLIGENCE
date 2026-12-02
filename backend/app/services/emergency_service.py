"""Simulated 108/112 emergency notification and dispatch handoff service."""

from datetime import datetime, timezone
from typing import Any, Optional
from uuid import uuid4

from pymongo import DESCENDING
from pymongo.database import Database

from app.core.exceptions import AppException, ConflictException, NotFoundException
from app.models.domain import DEFAULT_SIMULATION_NOTICE, EmergencyStatus, IncidentStatus
from app.schemas.emergency import (
    EmergencyHandoffRequest,
    EmergencyPrepareRequest,
    EmergencyRecordOut,
    EmergencyStatusUpdate,
)
from app.services.websocket_manager import ws_manager


def _doc_to_emergency_out(doc: dict[str, Any]) -> EmergencyRecordOut:
    """Convert a MongoDB emergency document into EmergencyRecordOut (always simulated=True)."""
    return EmergencyRecordOut(
        id=str(doc.get("emergency_id") or doc.get("_id")),
        incident_id=doc["incident_id"],
        camera_id=doc.get("camera_id"),
        junction_name=doc.get("junction_name"),
        service_type=doc.get("service_type", "108/112"),
        priority=doc.get("priority", "critical"),
        status=EmergencyStatus(doc.get("status", EmergencyStatus.PREPARED)),
        unit_assigned=doc.get("unit_assigned"),
        notes=doc.get("notes"),
        simulated=True,
        simulation_notice=doc.get("simulation_notice") or DEFAULT_SIMULATION_NOTICE,
        created_at=doc["created_at"],
        updated_at=doc.get("updated_at"),
    )


def _get_verified_incident(db: Database, incident_id: str) -> dict[str, Any]:
    """Ensure the referenced accident incident exists and has been verified."""
    incident = db["accidents"].find_one({"incident_id": incident_id})
    if not incident:
        raise NotFoundException(f"Accident incident '{incident_id}' not found")
    if incident.get("status") != IncidentStatus.VERIFIED.value:
        raise AppException(
            f"Incident '{incident_id}' must be verified before emergency handoff (current status: {incident.get('status')})",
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
    query: dict[str, Any] = {}
    if status is not None:
        query["status"] = status.value

    cursor = db["emergency_records"].find(query).sort("created_at", DESCENDING).limit(max(1, min(limit, 200)))
    return [_doc_to_emergency_out(doc) for doc in cursor]


async def prepare_emergency(
    db: Database,
    payload: EmergencyPrepareRequest,
    actor: dict[str, Any],
) -> EmergencyRecordOut:
    """Prepare a simulated 108/112 emergency record from a verified incident."""
    incident = _get_verified_incident(db, payload.incident_id)

    existing = db["emergency_records"].find_one({"incident_id": payload.incident_id})
    if existing:
        raise ConflictException(
            f"Emergency record already exists for incident '{payload.incident_id}'"
        )

    now = datetime.now(timezone.utc)
    emergency_id = f"EMG-{uuid4().hex[:8].upper()}"
    doc: dict[str, Any] = {
        "emergency_id": emergency_id,
        "incident_id": payload.incident_id,
        "camera_id": incident.get("camera_id"),
        "junction_name": incident.get("junction_name"),
        "service_type": payload.service_type,
        "priority": payload.priority,
        "status": EmergencyStatus.PREPARED.value,
        "unit_assigned": None,
        "notes": payload.notes,
        "simulated": True,
        "simulation_notice": DEFAULT_SIMULATION_NOTICE,
        "prepared_by": actor.get("username"),
        "created_at": now,
        "updated_at": now,
    }
    db["emergency_records"].insert_one(doc)
    result = _doc_to_emergency_out(doc)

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

    doc: Optional[dict[str, Any]] = None
    if payload.emergency_id:
        doc = db["emergency_records"].find_one({"emergency_id": payload.emergency_id})
        if not doc:
            raise NotFoundException(f"Emergency record '{payload.emergency_id}' not found")
    elif payload.incident_id:
        doc = db["emergency_records"].find_one({"incident_id": payload.incident_id})

    now = datetime.now(timezone.utc)
    unit_assigned = payload.unit_assigned or f"SIM-{payload.service_code.upper()}-UNIT-01"

    if doc is None:
        assert payload.incident_id is not None
        incident = _get_verified_incident(db, payload.incident_id)
        emergency_id = f"EMG-{uuid4().hex[:8].upper()}"
        doc = {
            "emergency_id": emergency_id,
            "incident_id": payload.incident_id,
            "camera_id": incident.get("camera_id"),
            "junction_name": incident.get("junction_name"),
            "service_type": payload.service_code,
            "priority": "critical",
            "status": EmergencyStatus.DISPATCHED_SIMULATED.value,
            "unit_assigned": unit_assigned,
            "notes": payload.notes,
            "simulated": True,
            "simulation_notice": DEFAULT_SIMULATION_NOTICE,
            "dispatched_by": actor.get("username"),
            "created_at": now,
            "updated_at": now,
        }
        db["emergency_records"].insert_one(doc)
    else:
        emergency_id = doc["emergency_id"]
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
        doc = db["emergency_records"].find_one({"emergency_id": emergency_id})

    result = _doc_to_emergency_out(doc)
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
    doc = db["emergency_records"].find_one({"emergency_id": emergency_id})
    if not doc:
        raise NotFoundException(f"Emergency record '{emergency_id}' not found")

    now = datetime.now(timezone.utc)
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
    result = _doc_to_emergency_out(updated_doc)

    await ws_manager.broadcast_event(
        channel="emergency",
        event_type="emergency.status_updated",
        payload=result.model_dump(mode="json"),
    )
    return result
