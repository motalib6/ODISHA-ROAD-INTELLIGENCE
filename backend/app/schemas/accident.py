"""AI accident candidate detection and verification schemas."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.domain import IncidentStatus, UserRole
from app.schemas.common import GeoJSONPoint


class GPSLocation(BaseModel):
    """GPS coordinates for an incident location."""

    model_config = ConfigDict(str_strip_whitespace=True)

    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    address: Optional[str] = Field(default=None, max_length=250)


class AccidentCandidateCreate(BaseModel):
    """Accident candidate submitted by the AI engine or an explicit test event."""

    model_config = ConfigDict(str_strip_whitespace=True)

    camera_id: str = Field(..., min_length=2, max_length=64)
    source: str = Field(..., min_length=2, max_length=64)
    is_test_event: bool = Field(default=False)
    confidence: float = Field(..., ge=0.0, le=1.0)
    video_evidence_ref: str = Field(..., min_length=3, max_length=512)
    gps_location: GPSLocation
    junction_name: Optional[str] = Field(default=None, max_length=120)
    severity: str = Field(default="high", max_length=32)
    description: Optional[str] = Field(default=None, max_length=500)
    detected_at: Optional[datetime] = None

    @model_validator(mode="after")
    def validate_authentic_source(self) -> "AccidentCandidateCreate":
        """Reject candidates unless they come from ai_engine or an explicit test event."""
        if self.source != "ai_engine" and not self.is_test_event:
            raise ValueError(
                "Accident candidate must have source='ai_engine' or is_test_event=True"
            )
        return self


class VerificationActionRequest(BaseModel):
    """Operator or admin decision payload to verify or reject an incident."""

    model_config = ConfigDict(str_strip_whitespace=True)

    notes: Optional[str] = Field(default=None, max_length=500)
    reason: Optional[str] = Field(default=None, max_length=300)


class VerificationHistoryEntry(BaseModel):
    """Audit trail entry for an incident verification/rejection action."""

    action: IncidentStatus
    actor_id: str
    actor_username: str
    actor_role: UserRole
    notes: Optional[str] = None
    timestamp: datetime


class AccidentOut(BaseModel):
    """Persisted accident candidate with verification history."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    camera_id: str
    source: str
    is_test_event: bool
    confidence: float
    video_evidence_ref: str
    gps_location: GPSLocation
    junction_name: Optional[str] = None
    severity: str
    description: Optional[str] = None
    status: IncidentStatus
    verification_history: list[VerificationHistoryEntry] = Field(default_factory=list)
    detected_at: datetime
    updated_at: Optional[datetime] = None


class AccidentCandidateOut(BaseModel):
    """AI-detected accident candidate awaiting mandatory human verification."""

    model_config = ConfigDict(from_attributes=True)

    incident_id: str
    camera_id: str
    timestamp: datetime | str
    incident_candidate_type: str
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    evidence_reference: str
    evidence_url: Optional[str] = None
    gps_coordinates: GPSLocation
    verification_status: Literal["PENDING"] = "PENDING"
    signals_triggered: list[str] = Field(default_factory=list)
    involved_vehicle_ids: list[int] = Field(default_factory=list)
    frame_window: Optional[dict[str, int]] = None
    limitations: list[str] = Field(default_factory=list)


class AccidentVideoAnalysisResponse(BaseModel):
    """Response from AI video accident candidate analysis."""

    camera_id: str
    total_frames: int = Field(..., ge=0)
    processed_frames: int = Field(..., ge=0)
    fps: float = Field(default=0.0, ge=0.0)
    device_requested: str = "cpu"
    device_used: str = "cpu"
    gpu_fallback_warning: Optional[str] = None
    candidates_detected: int = Field(..., ge=0)
    candidates: list[AccidentCandidateOut] = Field(default_factory=list)
    verification_required: bool = True
    limitations_summary: str


class AccidentIncidentCreate(BaseModel):
    """Schema for creating a document in the `accident_incidents` collection."""

    model_config = ConfigDict(str_strip_whitespace=True)

    incident_id: Optional[str] = Field(default=None, max_length=64)
    camera_id: str = Field(..., min_length=2, max_length=64)
    location: GeoJSONPoint
    incident_type: str = Field(default="collision", min_length=2, max_length=64)
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    evidence_reference: str = Field(..., min_length=3, max_length=512)
    detection_timestamp: Optional[datetime] = None
    verification_status: IncidentStatus = Field(default=IncidentStatus.PENDING)
    verified_by: Optional[str] = Field(default=None, max_length=120)
    verification_timestamp: Optional[datetime] = None
    rejection_reason: Optional[str] = Field(default=None, max_length=300)


class AccidentIncidentOut(BaseModel):
    """Persisted document from the `accident_incidents` collection."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    incident_id: str
    camera_id: str
    location: GeoJSONPoint
    incident_type: str
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    evidence_reference: str
    detection_timestamp: datetime
    verification_status: IncidentStatus
    verified_by: Optional[str] = None
    verification_timestamp: Optional[datetime] = None
    rejection_reason: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
