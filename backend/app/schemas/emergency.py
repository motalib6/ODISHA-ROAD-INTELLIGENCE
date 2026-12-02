"""Simulated 108/112 emergency handoff schemas."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.domain import DEFAULT_SIMULATION_NOTICE, EmergencyStatus


class EmergencyPrepareRequest(BaseModel):
    """Prepare a simulated emergency notification from a verified incident."""

    model_config = ConfigDict(str_strip_whitespace=True)

    incident_id: str = Field(..., min_length=2, max_length=64)
    service_type: str = Field(default="108/112", max_length=32)
    priority: str = Field(default="critical", max_length=32)
    notes: Optional[str] = Field(default=None, max_length=500)


class EmergencyHandoffRequest(BaseModel):
    """Trigger a simulated 108/112 dispatch handoff."""

    model_config = ConfigDict(str_strip_whitespace=True)

    emergency_id: Optional[str] = Field(default=None, max_length=64)
    incident_id: Optional[str] = Field(default=None, max_length=64)
    service_code: str = Field(
        default="108/112",
        pattern=r"^(108|112|108/112|ambulance|police|fire)$",
    )
    unit_assigned: Optional[str] = Field(default=None, max_length=64)
    notes: Optional[str] = Field(default=None, max_length=500)


class EmergencyStatusUpdate(BaseModel):
    """Update the simulated emergency response status."""

    model_config = ConfigDict(str_strip_whitespace=True)

    status: EmergencyStatus
    notes: Optional[str] = Field(default=None, max_length=500)


class EmergencyRecordOut(BaseModel):
    """Emergency handoff record — always marked as simulated."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    incident_id: str
    camera_id: Optional[str] = None
    junction_name: Optional[str] = None
    service_type: str
    priority: str
    status: EmergencyStatus
    unit_assigned: Optional[str] = None
    notes: Optional[str] = None
    simulated: Literal[True] = True
    simulation_notice: str = Field(default=DEFAULT_SIMULATION_NOTICE)
    created_at: datetime
    updated_at: Optional[datetime] = None
