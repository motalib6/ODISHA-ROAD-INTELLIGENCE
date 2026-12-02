"""AI camera network management endpoints."""

from typing import Any, Optional

from fastapi import APIRouter, Depends, Query, status
from pymongo.database import Database

from app.core.security import require_roles
from app.database.mongodb import get_db
from app.models.domain import CameraStatus, UserRole
from app.schemas.camera import CameraCreate, CameraOut, CameraStatusUpdate, CameraUpdate
from app.services import camera_service

router = APIRouter(prefix="/cameras", tags=["Cameras"])


@router.post(
    "",
    response_model=CameraOut,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new AI camera node",
)
def register_camera(
    payload: CameraCreate,
    _admin: dict[str, Any] = Depends(require_roles([UserRole.ADMIN.value])),
    db: Database = Depends(get_db),
) -> CameraOut:
    """Register a roadside AI camera node (admin only)."""
    return camera_service.register_camera(db, payload)


@router.get("", response_model=list[CameraOut], summary="List cameras with optional filters")
def list_cameras(
    status_filter: Optional[CameraStatus] = Query(default=None, alias="status"),
    corridor: Optional[str] = Query(default=None),
    city: Optional[str] = Query(default=None),
    ai_enabled: Optional[bool] = Query(default=None),
    search: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    skip: int = Query(default=0, ge=0),
    db: Database = Depends(get_db),
) -> list[CameraOut]:
    """List registered AI cameras filtered by status, corridor, city, or search text."""
    return camera_service.list_cameras(
        db=db,
        status=status_filter,
        corridor=corridor,
        city=city,
        ai_enabled=ai_enabled,
        search=search,
        limit=limit,
        skip=skip,
    )


@router.get("/{camera_id}", response_model=CameraOut, summary="Get camera details")
def get_camera(camera_id: str, db: Database = Depends(get_db)) -> CameraOut:
    """Retrieve a single camera node by camera_id."""
    return camera_service.get_camera(db, camera_id)


@router.put("/{camera_id}", response_model=CameraOut, summary="Update camera configuration")
def update_camera(
    camera_id: str,
    payload: CameraUpdate,
    _admin: dict[str, Any] = Depends(require_roles([UserRole.ADMIN.value])),
    db: Database = Depends(get_db),
) -> CameraOut:
    """Update camera configuration or location metadata (admin only)."""
    return camera_service.update_camera(db, camera_id, payload)


@router.patch("/{camera_id}/status", response_model=CameraOut, summary="Update camera status")
def update_camera_status(
    camera_id: str,
    payload: CameraStatusUpdate,
    _user: dict[str, Any] = Depends(require_roles([UserRole.ADMIN.value, UserRole.OPERATOR.value])),
    db: Database = Depends(get_db),
) -> CameraOut:
    """Update operational status of a camera node (admin or operator)."""
    return camera_service.update_camera_status(db, camera_id, payload)
