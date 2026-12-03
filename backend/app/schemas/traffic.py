"""Traffic classification and congestion prediction schemas."""

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.domain import CongestionLevel


class TrafficClassificationIn(BaseModel):
    """Input telemetry for traffic congestion classification."""

    model_config = ConfigDict(str_strip_whitespace=True)

    camera_id: str = Field(..., min_length=2, max_length=64)
    junction_name: str = Field(..., min_length=2, max_length=120)
    corridor: str = Field(default="bhubaneswar-primary", min_length=2, max_length=120)
    vehicle_count: int = Field(..., ge=0)
    average_speed_kmh: float = Field(..., ge=0.0, le=200.0)
    occupancy_percent: float = Field(default=0.0, ge=0.0, le=100.0)
    congestion_level: Optional[CongestionLevel] = None
    recorded_at: Optional[datetime] = None


class TrafficRecordOut(BaseModel):
    """Classified traffic record."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    camera_id: str
    junction_name: str
    corridor: str
    vehicle_count: int
    average_speed_kmh: float
    occupancy_percent: float
    congestion_level: CongestionLevel
    recorded_at: datetime
    demo_tag: Optional[str] = None


class JunctionTrafficStats(BaseModel):
    """Aggregated live traffic status for a junction."""

    junction_name: str
    corridor: str
    congestion_level: CongestionLevel
    vehicle_count: int = Field(..., ge=0)
    average_speed_kmh: float = Field(..., ge=0.0)
    occupancy_percent: float = Field(default=0.0, ge=0.0, le=100.0)
    camera_count: int = Field(default=1, ge=0)
    last_updated: datetime


class PredictionRecordCreate(BaseModel):
    """Payload to store a short-term congestion prediction."""

    model_config = ConfigDict(str_strip_whitespace=True)

    junction_name: str = Field(..., min_length=2, max_length=120)
    corridor: str = Field(default="bhubaneswar-primary", min_length=2, max_length=120)
    horizon_minutes: int = Field(default=30, ge=5, le=1440)
    predicted_congestion: CongestionLevel
    predicted_speed_kmh: float = Field(..., ge=0.0, le=200.0)
    predicted_volume: int = Field(..., ge=0)
    confidence: float = Field(..., ge=0.0, le=1.0)
    factors: list[str] = Field(default_factory=list)
    target_time: Optional[datetime] = None


class PredictionRecordOut(BaseModel):
    """Persisted congestion prediction record."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    junction_name: str
    corridor: str
    horizon_minutes: int
    predicted_congestion: CongestionLevel
    predicted_speed_kmh: float
    predicted_volume: int
    confidence: float
    factors: list[str] = Field(default_factory=list)
    target_time: datetime
    created_at: datetime
    demo_tag: Optional[str] = None


class VehicleCategoryDistributionIn(BaseModel):
    """Vehicle category counts for traffic intelligence prediction."""

    car: int = Field(default=0, ge=0)
    motorcycle: int = Field(default=0, ge=0)
    bus: int = Field(default=0, ge=0)
    truck: int = Field(default=0, ge=0)


class HistoricalObservationIn(BaseModel):
    """Historical traffic observation used for trend analysis."""

    model_config = ConfigDict(extra="allow")

    vehicle_count: Optional[int] = Field(default=None, ge=0)
    road_occupancy: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    occupancy_percent: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    average_speed_kmh: Optional[float] = Field(default=None, ge=0.0, le=200.0)
    congestion_level: Optional[str] = None
    timestamp: Optional[datetime] = None


class TrafficIntelligencePredictRequest(BaseModel):
    """Input payload for the Traffic Intelligence & Congestion Prediction Engine."""

    model_config = ConfigDict(str_strip_whitespace=True)

    junction_id: str = Field(..., min_length=2, max_length=64)
    junction_name: Optional[str] = Field(default=None, max_length=120)
    corridor: str = Field(default="bhubaneswar-primary", min_length=2, max_length=120)
    camera_id: Optional[str] = Field(default=None, max_length=64)
    vehicle_count: int = Field(default=0, ge=0)
    vehicle_category_distribution: VehicleCategoryDistributionIn = Field(
        default_factory=VehicleCategoryDistributionIn
    )
    road_occupancy: float = Field(default=0.0, ge=0.0, le=100.0)
    historical_observations: Optional[list[HistoricalObservationIn | dict[str, Any]]] = None
    time_of_day: Optional[int | float | str] = None
    day_of_week: Optional[int | str] = None
    horizon_minutes: int = Field(default=30, ge=5, le=1440)
    average_speed_kmh: Optional[float] = Field(default=None, ge=0.0, le=200.0)
    video_summary_id: Optional[str] = None


class TrafficIntelligencePredictResponse(BaseModel):
    """Structured output from the Traffic Intelligence & Congestion Prediction Engine."""

    model_config = ConfigDict(from_attributes=True)

    prediction_id: Optional[str] = None
    traffic_record_id: Optional[str] = None
    junction_id: str
    junction_name: str
    current_congestion_level: Literal["LOW", "MEDIUM", "HIGH"]
    predicted_congestion_level: Literal["LOW", "MEDIUM", "HIGH"]
    prediction_horizon: str
    horizon_minutes: int
    model_confidence: Optional[float] = None
    is_demo: bool
    demo_tag: Optional[str] = None
    model_type: str
    is_calibrated: bool = False
    analysis: dict[str, Any] = Field(default_factory=dict)
    video_summary_id: Optional[str] = None
    timestamp: datetime


class TrafficLogCreate(BaseModel):
    """Schema for writing a record to the `traffic_logs` collection."""

    model_config = ConfigDict(str_strip_whitespace=True)

    camera_id: str = Field(..., min_length=2, max_length=64)
    junction_name: str = Field(..., min_length=2, max_length=120)
    corridor: Optional[str] = Field(default=None, max_length=120)
    vehicle_counts: dict[str, int] = Field(default_factory=dict)
    road_occupancy: float = Field(default=0.0, ge=0.0, le=100.0)
    congestion_level: CongestionLevel | Literal["LOW", "MEDIUM", "HIGH"] = CongestionLevel.LOW
    average_speed_kmh: Optional[float] = Field(default=None, ge=0.0, le=200.0)
    recorded_at: Optional[datetime] = None


class TrafficLogOut(BaseModel):
    """Persisted document from the `traffic_logs` collection."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    camera_id: str
    junction_name: str
    corridor: Optional[str] = None
    vehicle_counts: dict[str, int] = Field(default_factory=dict)
    road_occupancy: float = Field(default=0.0, ge=0.0, le=100.0)
    congestion_level: str
    average_speed_kmh: Optional[float] = None
    recorded_at: datetime
    created_at: datetime
    demo_tag: Optional[str] = None


class TrafficPredictionCreate(BaseModel):
    """Schema for writing a prediction to the `traffic_predictions` collection."""

    model_config = ConfigDict(str_strip_whitespace=True)

    junction_id: str = Field(..., min_length=2, max_length=64)
    junction_name: str = Field(..., min_length=2, max_length=120)
    camera_id: Optional[str] = Field(default=None, max_length=64)
    corridor: str = Field(default="bhubaneswar-primary", min_length=2, max_length=120)
    horizon_minutes: int = Field(default=30, ge=5, le=1440)
    current_congestion_level: Literal["LOW", "MEDIUM", "HIGH"] = "LOW"
    predicted_congestion_level: Literal["LOW", "MEDIUM", "HIGH"] = "LOW"
    model_confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    predicted_speed_kmh: Optional[float] = Field(default=None, ge=0.0, le=200.0)
    predicted_volume: Optional[int] = Field(default=None, ge=0)
    factors: list[str] = Field(default_factory=list)
    target_time: Optional[datetime] = None


class TrafficPredictionOut(BaseModel):
    """Persisted prediction from the `traffic_predictions` collection."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    junction_id: str
    junction_name: str
    camera_id: Optional[str] = None
    corridor: str
    horizon_minutes: int
    current_congestion_level: str
    predicted_congestion_level: str
    model_confidence: Optional[float] = None
    predicted_speed_kmh: Optional[float] = None
    predicted_volume: Optional[int] = None
    factors: list[str] = Field(default_factory=list)
    target_time: Optional[datetime] = None
    created_at: datetime
    demo_tag: Optional[str] = None
