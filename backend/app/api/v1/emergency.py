"""Simulated 108/112 emergency handoff API routes."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from pymongo.database import Database

from app.core.security import require_roles
from app.database.mongodb import get_db
from app.models.domain import EmergencyStatus, UserRole
from app.schemas.emergency import (
    EmergencyHandoffRequest,
    EmergencyPrepareRequest,
    EmergencyRecordOut,
    EmergencyStatusUpdate,
)
from app.services import emergency_service

router = APIRouter(prefix="/emergency", tags=["Emergency"])

_OPS_ROLES = [UserRole.ADMIN.value, UserRole.OPERATOR.value]


@router.get("/queue", response_model=list[EmergencyRecordOut])
def get_emergency_queue(
    status_filter: Optional[EmergencyStatus] = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    db: Database = Depends(get_db),
    _current_user: dict = Depends(require_roles(_OPS_ROLES)),
) -> list[EmergencyRecordOut]:
    """List simulated 108/112 emergency handoff records."""
    return emergency_service.get_emergency_queue(db=db, status=status_filter, limit=limit)


@router.post("/prepare", response_model=EmergencyRecordOut, status_code=status.HTTP_201_CREATED)
async def prepare_emergency(
    payload: EmergencyPrepareRequest,
    db: Database = Depends(get_db),
    current_user: dict = Depends(require_roles(_OPS_ROLES)),
) -> EmergencyRecordOut:
    """Prepare a simulated 108/112 emergency notification from a verified incident."""
    return await emergency_service.prepare_emergency(db, payload, current_user)


@router.post("/dispatch", response_model=EmergencyRecordOut)
async def dispatch_emergency(
    payload: EmergencyHandoffRequest,
    db: Database = Depends(get_db),
    current_user: dict = Depends(require_roles(_OPS_ROLES)),
) -> EmergencyRecordOut:
    """Trigger a SIMULATED 108/112 emergency dispatch handoff."""
    return await emergency_service.dispatch_emergency(db, payload, current_user)


@router.patch("/{emergency_id}/status", response_model=EmergencyRecordOut)
async def update_emergency_status(
    emergency_id: str,
    payload: EmergencyStatusUpdate,
    db: Database = Depends(get_db),
    current_user: dict = Depends(require_roles(_OPS_ROLES)),
) -> EmergencyRecordOut:
    """Update the response status of a simulated emergency handoff record."""
    return await emergency_service.update_emergency_status(db, emergency_id, payload, current_user)
