"""Pydantic v2 schemas for YOLOv8 + ByteTrack video vehicle detection."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class BoundingBoxSchema(BaseModel):
    """Pixel-coordinate bounding box for a detected vehicle."""

    x1: float
    y1: float
    x2: float
    y2: float
    width: float = Field(..., ge=0.0)
    height: float = Field(..., ge=0.0)


class VideoVehicleDetectionRecord(BaseModel):
    """Single tracked vehicle detection record within a video frame."""

    camera_id: str
    frame_number: int = Field(..., ge=1)
    timestamp: str
    vehicle_id: int
    vehicle_class: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    bounding_box: BoundingBoxSchema
    vehicle_count: int = Field(..., ge=0)
    road_occupancy: float = Field(..., ge=0.0, le=1.0)


class UniqueCountsByClass(BaseModel):
    """Vehicle counts broken down by tracked COCO vehicle classes."""

    car: int = Field(default=0, ge=0)
    motorcycle: int = Field(default=0, ge=0)
    bus: int = Field(default=0, ge=0)
    truck: int = Field(default=0, ge=0)


class PerFrameCountSchema(BaseModel):
    """Per-frame vehicle count and road occupancy metrics."""

    frame_number: int = Field(..., ge=1)
    timestamp: str
    vehicle_count: int = Field(..., ge=0)
    road_occupancy: float = Field(..., ge=0.0, le=1.0)
    counts_by_class: UniqueCountsByClass


class VideoDetectionSummary(BaseModel):
    """Aggregated summary for a processed road video."""

    model_config = ConfigDict(from_attributes=True)

    summary_id: str
    camera_id: str
    total_frames: int = Field(..., ge=0)
    processed_frames: int = Field(..., ge=0)
    fps: float = Field(..., ge=0.0)
    frame_width: int = Field(..., ge=0)
    frame_height: int = Field(..., ge=0)
    duration_seconds: float = Field(..., ge=0.0)
    unique_vehicle_count: int = Field(..., ge=0)
    unique_counts_by_class: UniqueCountsByClass
    total_detections: int = Field(..., ge=0)
    per_frame_counts: list[PerFrameCountSchema] = Field(default_factory=list)
    avg_road_occupancy: float = Field(..., ge=0.0, le=1.0)
    max_road_occupancy: float = Field(..., ge=0.0, le=1.0)
    device_requested: str
    device_used: str
    gpu_fallback_warning: Optional[str] = None
    model_name: str
    annotated_video_path: str
    annotated_video_url: str
    sample_frames_base64: list[str] = Field(default_factory=list)
    created_at: datetime


class VideoDetectionResponse(BaseModel):
    """Full response returned after video vehicle detection or summary detail lookup."""

    model_config = ConfigDict(from_attributes=True)

    summary_id: str
    summary: VideoDetectionSummary
    detections: list[VideoVehicleDetectionRecord] = Field(default_factory=list)
    annotated_video_url: str
