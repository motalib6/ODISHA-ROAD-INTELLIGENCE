"""Vehicle detection and lane occupancy schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class VehicleCategoryCounts(BaseModel):
    """Aggregated counts by vehicle class."""

    cars: int = Field(default=0, ge=0)
    two_wheelers: int = Field(default=0, ge=0)
    buses: int = Field(default=0, ge=0)
    trucks: int = Field(default=0, ge=0)
    autos: int = Field(default=0, ge=0)
    emergency_vehicles: int = Field(default=0, ge=0)
    total: int = Field(default=0, ge=0)


class VehicleDetectionCreate(BaseModel):
    """Incoming vehicle detection telemetry from an AI camera node."""

    model_config = ConfigDict(str_strip_whitespace=True)

    camera_id: str = Field(..., min_length=2, max_length=64)
    junction_name: Optional[str] = Field(default=None, max_length=120)
    corridor: Optional[str] = Field(default=None, max_length=120)
    vehicle_type: str = Field(..., min_length=2, max_length=40)
    count: int = Field(default=1, ge=0)
    confidence: float = Field(default=0.9, ge=0.0, le=1.0)
    speed_kmh: Optional[float] = Field(default=None, ge=0.0, le=250.0)
    category_counts: Optional[VehicleCategoryCounts] = None
    detected_at: Optional[datetime] = None


class VehicleDetectionOut(BaseModel):
    """Persisted vehicle detection record."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    camera_id: str
    junction_name: Optional[str] = None
    corridor: Optional[str] = None
    vehicle_type: str
    count: int
    confidence: float
    speed_kmh: Optional[float] = None
    category_counts: Optional[VehicleCategoryCounts] = None
    detected_at: datetime
    demo_tag: Optional[str] = None


class CameraVehicleStats(BaseModel):
    """Per-camera aggregated vehicle detection statistics."""

    camera_id: str
    camera_name: Optional[str] = None
    junction_name: Optional[str] = None
    total_vehicles: int = Field(default=0, ge=0)
    average_speed_kmh: float = Field(default=0.0, ge=0.0)
    category_counts: VehicleCategoryCounts
    last_updated: Optional[datetime] = None


class TrafficOccupancyCreate(BaseModel):
    """Roadway / lane occupancy measurement."""

    model_config = ConfigDict(str_strip_whitespace=True)

    camera_id: str = Field(..., min_length=2, max_length=64)
    junction_name: Optional[str] = Field(default=None, max_length=120)
    lane_id: Optional[str] = Field(default=None, max_length=32)
    occupancy_percent: float = Field(..., ge=0.0, le=100.0)
    queue_length_m: Optional[float] = Field(default=None, ge=0.0)
    recorded_at: Optional[datetime] = None


class TrafficOccupancyOut(BaseModel):
    """Persisted lane occupancy measurement."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    camera_id: str
    junction_name: Optional[str] = None
    lane_id: Optional[str] = None
    occupancy_percent: float
    queue_length_m: Optional[float] = None
    recorded_at: datetime
    demo_tag: Optional[str] = None
