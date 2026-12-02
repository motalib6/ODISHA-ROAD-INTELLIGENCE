"""Vehicle detection, category count, and lane occupancy endpoints."""

from typing import Any, Optional

from fastapi import APIRouter, Depends, Query, status
from pymongo.database import Database

from app.core.security import require_roles
from app.database.mongodb import get_db
from app.models.domain import UserRole
from app.schemas.vehicle import (
    CameraVehicleStats,
    TrafficOccupancyCreate,
    TrafficOccupancyOut,
    VehicleCategoryCounts,
    VehicleDetectionCreate,
    VehicleDetectionOut,
)
from app.services import vehicle_service

router = APIRouter(prefix="/vehicles", tags=["Vehicles"])


@router.post(
    "/detections",
    response_model=VehicleDetectionOut,
    status_code=status.HTTP_201_CREATED,
    summary="Record vehicle detection telemetry",
)
async def create_detection(
    payload: VehicleDetectionCreate,
    _user: dict[str, Any] = Depends(require_roles([UserRole.ADMIN.value, UserRole.OPERATOR.value])),
    db: Database = Depends(get_db),
) -> VehicleDetectionOut:
    """Record vehicle detection telemetry and broadcast an update on the 'vehicles' WS channel."""
    record = vehicle_service.record_detection(db, payload)
    await vehicle_service.broadcast_vehicle_update(
        "vehicle.detection_recorded",
        record.model_dump(mode="json"),
    )
    return record


@router.get("/detections", response_model=list[VehicleDetectionOut], summary="List vehicle detections")
def list_detections(
    camera_id: Optional[str] = Query(default=None),
    vehicle_type: Optional[str] = Query(default=None),
    corridor: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    skip: int = Query(default=0, ge=0),
    db: Database = Depends(get_db),
) -> list[VehicleDetectionOut]:
    """List recent vehicle detection records."""
    return vehicle_service.list_detections(
        db=db,
        camera_id=camera_id,
        vehicle_type=vehicle_type,
        corridor=corridor,
        limit=limit,
        skip=skip,
    )


@router.get("/counts", response_model=VehicleCategoryCounts, summary="Get vehicle category counts")
def get_vehicle_counts(
    camera_id: Optional[str] = Query(default=None),
    corridor: Optional[str] = Query(default=None),
    db: Database = Depends(get_db),
) -> VehicleCategoryCounts:
    """Return aggregated vehicle counts broken down by category."""
    return vehicle_service.get_category_counts(db=db, camera_id=camera_id, corridor=corridor)


@router.get(
    "/cameras/{camera_id}/stats",
    response_model=CameraVehicleStats,
    summary="Get camera-wise vehicle statistics",
)
def get_camera_stats(camera_id: str, db: Database = Depends(get_db)) -> CameraVehicleStats:
    """Return aggregated vehicle counts and average speed for a specific camera."""
    return vehicle_service.get_camera_vehicle_stats(db, camera_id)


@router.post(
    "/occupancy",
    response_model=TrafficOccupancyOut,
    status_code=status.HTTP_201_CREATED,
    summary="Record roadway occupancy measurement",
)
async def create_occupancy(
    payload: TrafficOccupancyCreate,
    _user: dict[str, Any] = Depends(require_roles([UserRole.ADMIN.value, UserRole.OPERATOR.value])),
    db: Database = Depends(get_db),
) -> TrafficOccupancyOut:
    """Record a lane/roadway occupancy measurement and broadcast on the 'vehicles' WS channel."""
    record = vehicle_service.record_occupancy(db, payload)
    await vehicle_service.broadcast_vehicle_update(
        "vehicle.occupancy_recorded",
        record.model_dump(mode="json"),
    )
    return record


@router.get("/occupancy", response_model=list[TrafficOccupancyOut], summary="List roadway occupancy records")
def list_occupancy(
    camera_id: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    skip: int = Query(default=0, ge=0),
    db: Database = Depends(get_db),
) -> list[TrafficOccupancyOut]:
    """List recent lane occupancy measurements."""
    return vehicle_service.list_occupancy(db=db, camera_id=camera_id, limit=limit, skip=skip)
