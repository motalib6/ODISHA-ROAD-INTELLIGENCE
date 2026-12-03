"""Camera network schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.domain import CameraStatus
from app.schemas.common import GeoJSONPoint


class CameraLocation(BaseModel):
    """Geographic and corridor metadata for a roadside camera."""

    model_config = ConfigDict(str_strip_whitespace=True)

    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    junction_name: str = Field(..., min_length=2, max_length=120)
    corridor: str = Field(..., min_length=2, max_length=120)
    city: str = Field(default="Bhubaneswar", min_length=2, max_length=80)
    district: str = Field(default="Khordha", min_length=2, max_length=80)

    def to_geojson(self) -> GeoJSONPoint:
        """Return a GeoJSONPoint representation [longitude, latitude]."""
        return GeoJSONPoint.from_lat_lon(self.latitude, self.longitude)


class CameraCreate(BaseModel):
    """Payload to register a new AI camera node."""

    model_config = ConfigDict(str_strip_whitespace=True)

    camera_id: str = Field(..., min_length=2, max_length=64)
    name: str = Field(..., min_length=2, max_length=120)
    location: CameraLocation
    stream_url: Optional[str] = Field(default=None, max_length=512)
    status: CameraStatus = Field(default=CameraStatus.ONLINE)
    fps: int = Field(default=30, ge=1, le=120)
    resolution: str = Field(default="1920x1080", max_length=32)
    ai_enabled: bool = Field(default=True)
    tags: list[str] = Field(default_factory=list)


class CameraUpdate(BaseModel):
    """Partial update payload for an existing camera."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    location: Optional[CameraLocation] = None
    stream_url: Optional[str] = Field(default=None, max_length=512)
    status: Optional[CameraStatus] = None
    fps: Optional[int] = Field(default=None, ge=1, le=120)
    resolution: Optional[str] = Field(default=None, max_length=32)
    ai_enabled: Optional[bool] = None
    tags: Optional[list[str]] = None


class CameraStatusUpdate(BaseModel):
    """Operational status transition payload for a camera."""

    model_config = ConfigDict(str_strip_whitespace=True)

    status: CameraStatus
    reason: Optional[str] = Field(default=None, max_length=300)


class CameraOut(BaseModel):
    """Camera record returned by API endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    camera_id: str
    name: str
    location: CameraLocation
    stream_url: Optional[str] = None
    status: CameraStatus
    fps: int
    resolution: str
    ai_enabled: bool
    tags: list[str] = Field(default_factory=list)
    demo_tag: Optional[str] = None
    last_heartbeat: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    geo_location: Optional[GeoJSONPoint] = None


class CameraDocument(BaseModel):
    """MongoDB camera document schema with GeoJSON Point location for 2dsphere queries."""

    model_config = ConfigDict(from_attributes=True)

    camera_id: str = Field(..., min_length=2, max_length=64)
    name: str = Field(..., min_length=2, max_length=120)
    location: GeoJSONPoint
    junction_name: Optional[str] = Field(default=None, max_length=120)
    corridor: Optional[str] = Field(default=None, max_length=120)
    city: str = Field(default="Bhubaneswar", max_length=80)
    district: str = Field(default="Khordha", max_length=80)
    stream_url: Optional[str] = Field(default=None, max_length=512)
    status: CameraStatus = Field(default=CameraStatus.ONLINE)
    fps: int = Field(default=30, ge=1, le=120)
    resolution: str = Field(default="1920x1080", max_length=32)
    ai_enabled: bool = Field(default=True)
    tags: list[str] = Field(default_factory=list)
    demo_tag: Optional[str] = None
    last_heartbeat: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
