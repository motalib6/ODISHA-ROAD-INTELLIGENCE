"""Smart route planning schemas."""

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.domain import CongestionLevel


class RoutePlanRequest(BaseModel):
    """Request to compute optimal and alternative routes between two points."""

    model_config = ConfigDict(str_strip_whitespace=True)

    origin: str = Field(..., min_length=2, max_length=150)
    destination: str = Field(..., min_length=2, max_length=150)
    corridor: Optional[str] = Field(default=None, max_length=120)
    avoid_congestion: bool = Field(default=True)
    vehicle_type: str = Field(default="car", max_length=32)


class RouteAlternativeOut(BaseModel):
    """Single route option with distance, ETA, and congestion metadata."""

    route_id: str
    name: str
    waypoints: list[str] = Field(default_factory=list)
    distance_km: float = Field(..., ge=0.0)
    estimated_time_minutes: float = Field(..., ge=0.0)
    congestion_level: CongestionLevel
    is_recommended: bool = False
    delay_minutes: float = Field(default=0.0, ge=0.0)


class RoutePlanResponse(BaseModel):
    """Computed route plan with recommended and alternative paths."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    origin: str
    destination: str
    recommended_route: RouteAlternativeOut
    alternatives: list[RouteAlternativeOut] = Field(default_factory=list)
    created_at: datetime
    demo_tag: Optional[str] = None


class SmartRoutePoint(BaseModel):
    """Geographic coordinate point with optional human-readable label."""

    lat: float = Field(..., ge=-90.0, le=90.0)
    lng: float = Field(..., ge=-180.0, le=180.0)
    label: Optional[str] = None


class SmartRoutePlanRequest(BaseModel):
    """Coordinate-based OSRM smart route planning request."""

    model_config = ConfigDict(str_strip_whitespace=True)

    origin_lat: float = Field(..., ge=-90.0, le=90.0)
    origin_lng: float = Field(..., ge=-180.0, le=180.0)
    destination_lat: float = Field(..., ge=-90.0, le=90.0)
    destination_lng: float = Field(..., ge=-180.0, le=180.0)
    origin_label: Optional[str] = Field(default=None, max_length=150)
    destination_label: Optional[str] = Field(default=None, max_length=150)
    corridor: Optional[str] = Field(default=None, max_length=120)


class CongestedSegmentOut(BaseModel):
    """Congested road segment along an OSRM route."""

    segment_index: int = Field(..., ge=0)
    start_coord: list[float]
    end_coord: list[float]
    congestion_level: Literal["LOW", "MEDIUM", "HIGH"]
    reason: str
    is_demo: bool = False


class SmartRouteOptionOut(BaseModel):
    """Evaluated OSRM route option with congestion analysis and GeoJSON geometry."""

    route_id: str
    name: str
    distance_km: float = Field(..., ge=0.0)
    estimated_duration_minutes: float = Field(..., ge=0.0)
    congestion_level: Literal["LOW", "MEDIUM", "HIGH"]
    congested_segments_count: int = Field(..., ge=0)
    congested_segments: list[CongestedSegmentOut] = Field(default_factory=list)
    recommendation_reason: str
    is_recommended: bool = False
    geometry: dict[str, Any]
    is_demo_congestion: bool
    demo_tag: Optional[str] = None
    congestion_source: Literal["traffic_module", "simulated_demo"]


class SmartRoutePlanResponse(BaseModel):
    """OSRM smart route comparison response with explicit provider notice."""

    model_config = ConfigDict(from_attributes=True)

    search_id: str
    origin: SmartRoutePoint
    destination: SmartRoutePoint
    recommended_route: SmartRouteOptionOut
    alternatives: list[SmartRouteOptionOut] = Field(default_factory=list)
    routing_provider: str = "OSRM (OpenStreetMap)"
    osrm_notice: str = "OSRM provides road routing only, not live traffic information."
    is_demo_congestion: bool
    demo_tag: Optional[str] = None
    created_at: datetime
