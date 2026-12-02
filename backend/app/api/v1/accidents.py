"""Accident candidate detection and verification API routes."""

from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from pymongo.database import Database

from app.api.v1.video_detection import _save_temp_upload, _validate_upload_metadata
from app.core.config import settings
from app.core.exceptions import AppException, NotFoundException
from app.core.security import require_roles
from app.database.mongodb import get_db
from app.models.domain import IncidentStatus, UserRole
from app.schemas.accident import (
    AccidentCandidateCreate,
    AccidentOut,
    AccidentVideoAnalysisResponse,
    VerificationActionRequest,
)
from app.services import accident_service
from app.services.accident_detection_service import AccidentDetectionConfig, accident_detection_service

router = APIRouter(prefix="/accidents", tags=["Accidents"])

_OPS_ROLES = [UserRole.ADMIN.value, UserRole.OPERATOR.value]


@router.post("", response_model=AccidentOut, status_code=status.HTTP_201_CREATED)
async def create_accident_candidate(
    payload: AccidentCandidateCreate,
    db: Database = Depends(get_db),
    _current_user: dict = Depends(require_roles(_OPS_ROLES)),
) -> AccidentOut:
    """Ingest an AI-detected or explicitly labeled test accident candidate."""
    return await accident_service.create_accident_candidate(db, payload)


@router.get("", response_model=list[AccidentOut])
def list_accidents(
    status_filter: Optional[IncidentStatus] = Query(default=None, alias="status"),
    camera_id: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: Database = Depends(get_db),
    _current_user: dict = Depends(require_roles(_OPS_ROLES)),
) -> list[AccidentOut]:
    """List accident candidates with optional status and camera filters."""
    return accident_service.list_accidents(
        db=db,
        status=status_filter,
        camera_id=camera_id,
        limit=limit,
    )


@router.get("/{incident_id}", response_model=AccidentOut)
def get_accident(
    incident_id: str,
    db: Database = Depends(get_db),
    _current_user: dict = Depends(require_roles(_OPS_ROLES)),
) -> AccidentOut:
    """Fetch a single accident candidate by incident_id."""
    return accident_service.get_accident(db, incident_id)


@router.post("/{incident_id}/verify", response_model=AccidentOut)
async def verify_accident(
    incident_id: str,
    payload: VerificationActionRequest,
    db: Database = Depends(get_db),
    current_user: dict = Depends(require_roles(_OPS_ROLES)),
) -> AccidentOut:
    """Verify a pending accident candidate and record audit history."""
    return await accident_service.verify_accident(db, incident_id, payload, current_user)


@router.post("/{incident_id}/reject", response_model=AccidentOut)
async def reject_accident(
    incident_id: str,
    payload: VerificationActionRequest,
    db: Database = Depends(get_db),
    current_user: dict = Depends(require_roles(_OPS_ROLES)),
) -> AccidentOut:
    """Reject a pending accident candidate and record audit history."""
    return await accident_service.reject_accident(db, incident_id, payload, current_user)


def _get_evidence_dir() -> Path:
    """Resolve and ensure the directory used to store accident video evidence clips."""
    configured = Path(settings.ACCIDENT_EVIDENCE_DIR)
    if not configured.is_absolute():
        backend_root = Path(__file__).resolve().parents[3]
        configured = backend_root / configured
    configured.mkdir(parents=True, exist_ok=True)
    return configured


@router.post(
    "/analyze-video",
    response_model=AccidentVideoAnalysisResponse,
    status_code=status.HTTP_200_OK,
    summary="Analyze an uploaded road video for AI accident candidates",
)
async def analyze_video_for_accidents(
    file: UploadFile = File(..., description="Road traffic video file (.mp4, .avi, .mov, .mkv, .webm)"),
    camera_id: str = Form(..., min_length=2, max_length=64),
    latitude: Optional[float] = Form(default=None, ge=-90.0, le=90.0),
    longitude: Optional[float] = Form(default=None, ge=-180.0, le=180.0),
    address: Optional[str] = Form(default=None, max_length=250),
    junction_name: Optional[str] = Form(default=None, max_length=120),
    use_gpu: bool = Form(default=False),
    frame_stride: int = Form(default=1, ge=1, le=30),
    db: Database = Depends(get_db),
) -> AccidentVideoAnalysisResponse:
    """Detect multi-signal accident candidates and queue them as PENDING for human verification."""
    suffix = _validate_upload_metadata(file)
    clean_camera_id = camera_id.strip()
    gps_coordinates, resolved_junction = accident_service.resolve_camera_gps(
        db=db,
        camera_id=clean_camera_id,
        latitude=latitude,
        longitude=longitude,
        address=address,
        junction_name=junction_name,
    )

    temp_path: Path | None = None
    try:
        temp_path = await _save_temp_upload(file, suffix)
        evidence_dir = _get_evidence_dir()
        config = AccidentDetectionConfig(
            model_path=settings.VIDEO_DETECTION_MODEL,
            tracker_config=settings.VIDEO_TRACKER_CONFIG,
            conf_threshold=settings.VIDEO_DEFAULT_CONF_THRESHOLD,
            frame_stride=frame_stride,
            use_gpu=use_gpu,
        )
        analysis_result = await run_in_threadpool(
            accident_detection_service.analyze_video,
            temp_path,
            clean_camera_id,
            evidence_dir,
            config,
        )
        return await accident_service.persist_video_accident_candidates(
            db=db,
            analysis_result=analysis_result,
            gps_coordinates=gps_coordinates,
            junction_name=resolved_junction,
        )
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
        await file.close()


@router.get(
    "/evidence/{filename}",
    summary="Download an accident evidence video clip",
)
def get_accident_evidence(filename: str) -> FileResponse:
    """Serve an annotated accident evidence MP4 clip by filename."""
    if Path(filename).name != filename or ".." in filename:
        raise AppException(
            message="Invalid evidence filename",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="INVALID_FILENAME",
        )

    file_path = _get_evidence_dir() / filename
    if not file_path.is_file():
        raise NotFoundException(f"Accident evidence '{filename}' not found")

    return FileResponse(path=file_path, media_type="video/mp4", filename=filename)
