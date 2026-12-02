"""Traffic, incident, and camera analytics report schemas."""

from typing import Optional

from pydantic import BaseModel, Field

from app.models.domain import CongestionLevel
from app.schemas.vehicle import VehicleCategoryCounts


class DailyTrafficStatsOut(BaseModel):
    """Daily aggregated traffic metrics."""

    date: str = Field(..., min_length=8, max_length=32)
    corridor: Optional[str] = None
    total_vehicles: int = Field(..., ge=0)
    average_speed_kmh: float = Field(..., ge=0.0)
    peak_congestion_level: CongestionLevel
    peak_hour: Optional[str] = None
    category_breakdown: Optional[VehicleCategoryCounts] = None
    demo_tag: Optional[str] = None


class WeeklyTrafficReportOut(BaseModel):
    """Weekly traffic summary across corridors and junctions."""

    week_start: str = Field(..., min_length=8, max_length=32)
    week_end: str = Field(..., min_length=8, max_length=32)
    total_vehicles: int = Field(..., ge=0)
    average_daily_vehicles: float = Field(..., ge=0.0)
    average_speed_kmh: float = Field(..., ge=0.0)
    daily_stats: list[DailyTrafficStatsOut] = Field(default_factory=list)
    busiest_junction: Optional[str] = None
    demo_tag: Optional[str] = None


class IncidentAnalyticsOut(BaseModel):
    """Incident verification and confidence analytics."""

    total_incidents: int = Field(..., ge=0)
    pending_count: int = Field(..., ge=0)
    verified_count: int = Field(..., ge=0)
    rejected_count: int = Field(..., ge=0)
    average_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    by_camera: dict[str, int] = Field(default_factory=dict)
    by_status: dict[str, int] = Field(default_factory=dict)


class CameraAnalyticsOut(BaseModel):
    """Camera network health and corridor distribution analytics."""

    total_cameras: int = Field(..., ge=0)
    online_count: int = Field(..., ge=0)
    offline_count: int = Field(..., ge=0)
    maintenance_count: int = Field(..., ge=0)
    uptime_percentage: float = Field(default=0.0, ge=0.0, le=100.0)
    by_corridor: dict[str, int] = Field(default_factory=dict)
