"""Video upload and YOLOv8 + ByteTrack vehicle detection endpoints."""

from datetime import datetime, timezone
from pathlib import Path
import tempfile
from typing import Any, Optional
import uuid

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from pymongo import DESCENDING
from pymongo.database import Database

from app.core.config import settings
from app.core.exceptions import AppException, NotFoundException
from app.core.logging import get_logger
from app.database.mongodb import get_db
from app.schemas.video_detection import (
    VideoDetectionResponse,
    VideoDetectionSummary,
    VideoVehicleDetectionRecord,
)
from app.services.video_detection_service import DetectionConfig, video_detection_service

logger = get_logger(__name__)

router = APIRouter(prefix="/vehicles", tags=["Vehicles"])

ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}
_UPLOAD_CHUNK_SIZE = 1024 * 1024  # 1 MB
_COLLECTION_NAME = "video_detection_summaries"


def _get_output_dir() -> Path:
    """Resolve and ensure the directory used to store annotated output videos."""
    configured = Path(settings.VIDEO_OUTPUT_DIR)
    if not configured.is_absolute():
        backend_root = Path(__file__).resolve().parents[3]
        configured = backend_root / configured
    configured.mkdir(parents=True, exist_ok=True)
    return configured


def _validate_upload_metadata(file: UploadFile) -> str:
    """Validate uploaded video filename extension and content type, returning the suffix."""
    filename = file.filename or ""
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_VIDEO_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_VIDEO_EXTENSIONS))
        raise AppException(
            message=f"Unsupported video file extension '{suffix or 'none'}'. Allowed: {allowed}",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="UNSUPPORTED_MEDIA_FORMAT",
        )

    content_type = (file.content_type or "").strip().lower()
    if content_type and not (
        content_type.startswith("video/") or content_type == "application/octet-stream"
    ):
        raise AppException(
            message=f"Invalid content type '{content_type}' for video upload",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="INVALID_CONTENT_TYPE",
        )
    return suffix


async def _save_temp_upload(file: UploadFile, suffix: str) -> Path:
    """Stream an UploadFile to a temporary file while enforcing non-empty and size limits."""
    max_bytes = max(1, settings.VIDEO_UPLOAD_MAX_SIZE_MB) * 1024 * 1024
    total_bytes = 0
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    temp_path = Path(temp_file.name)

    try:
        while True:
            chunk = await file.read(_UPLOAD_CHUNK_SIZE)
            if not chunk:
                break
            total_bytes += len(chunk)
            if total_bytes > max_bytes:
                temp_file.close()
                temp_path.unlink(missing_ok=True)
                raise AppException(
                    message=f"Video file exceeds maximum allowed size of {settings.VIDEO_UPLOAD_MAX_SIZE_MB} MB",
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    error_code="FILE_TOO_LARGE",
                )
            temp_file.write(chunk)
        temp_file.close()
    except Exception:
        temp_file.close()
        temp_path.unlink(missing_ok=True)
        raise

    if total_bytes == 0:
        temp_path.unlink(missing_ok=True)
        raise AppException(
            message="Uploaded video file is empty",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="EMPTY_FILE",
        )

    return temp_path


def _doc_to_summary(doc: dict[str, Any]) -> VideoDetectionSummary:
    """Convert a MongoDB video_detection_summaries document to VideoDetectionSummary."""
    return VideoDetectionSummary(
        summary_id=doc["summary_id"],
        camera_id=doc["camera_id"],
        total_frames=doc["total_frames"],
        processed_frames=doc["processed_frames"],
        fps=doc["fps"],
        frame_width=doc["frame_width"],
        frame_height=doc["frame_height"],
        duration_seconds=doc["duration_seconds"],
        unique_vehicle_count=doc["unique_vehicle_count"],
        unique_counts_by_class=doc["unique_counts_by_class"],
        total_detections=doc["total_detections"],
        per_frame_counts=doc.get("per_frame_counts", []),
        avg_road_occupancy=doc["avg_road_occupancy"],
        max_road_occupancy=doc["max_road_occupancy"],
        device_requested=doc["device_requested"],
        device_used=doc["device_used"],
        gpu_fallback_warning=doc.get("gpu_fallback_warning"),
        model_name=doc["model_name"],
        annotated_video_path=doc["annotated_video_path"],
        annotated_video_url=doc["annotated_video_url"],
        sample_frames_base64=doc.get("sample_frames_base64", []),
        created_at=doc.get("created_at") or datetime.now(timezone.utc),
    )


@router.post(
    "/detect-video",
    response_model=VideoDetectionResponse,
    status_code=status.HTTP_200_OK,
    summary="Upload a road video for YOLOv8 + ByteTrack vehicle detection",
)
async def detect_video(
    file: UploadFile = File(..., description="Road traffic video file (.mp4, .avi, .mov, .mkv, .webm)"),
    camera_id: str = Form(..., min_length=2, max_length=64),
    use_gpu: bool = Form(default=False),
    frame_stride: int = Form(default=1, ge=1, le=30),
    conf_threshold: Optional[float] = Form(default=None, gt=0.0, le=1.0),
    max_sample_frames: int = Form(default=0, ge=0, le=20),
    db: Database = Depends(get_db),
) -> VideoDetectionResponse:
    """Process an uploaded road video, persist summary metrics, and return detections + annotated video URL."""
    suffix = _validate_upload_metadata(file)
    temp_path: Path | None = None

    try:
        temp_path = await _save_temp_upload(file, suffix)
        output_dir = _get_output_dir()
        summary_id = f"vid-{uuid.uuid4().hex[:12]}"
        output_filename = f"{summary_id}_annotated.mp4"

        effective_conf = (
            conf_threshold if conf_threshold is not None else settings.VIDEO_DEFAULT_CONF_THRESHOLD
        )
        config = DetectionConfig(
            model_path=settings.VIDEO_DETECTION_MODEL,
            tracker_config=settings.VIDEO_TRACKER_CONFIG,
            conf_threshold=effective_conf,
            frame_stride=frame_stride,
            use_gpu=use_gpu,
            max_sample_frames=max_sample_frames,
        )

        result = await run_in_threadpool(
            video_detection_service.process_video,
            temp_path,
            camera_id.strip(),
            output_dir,
            config,
            output_filename,
        )

        raw_summary = dict(result["summary"])
        raw_detections = list(result.get("detections", []))
        annotated_filename = Path(raw_summary["annotated_video_path"]).name
        annotated_video_url = f"{settings.API_V1_PREFIX}/vehicles/annotated-videos/{annotated_filename}"
        created_at = datetime.now(timezone.utc)

        summary_doc: dict[str, Any] = {
            **raw_summary,
            "summary_id": summary_id,
            "annotated_video_url": annotated_video_url,
            "created_at": created_at,
        }
        persist_doc = {
            **summary_doc,
            "detections": raw_detections,
        }
        db[_COLLECTION_NAME].insert_one(persist_doc)

        summary_model = VideoDetectionSummary(**summary_doc)
        detection_models = [VideoVehicleDetectionRecord(**item) for item in raw_detections]

        return VideoDetectionResponse(
            summary_id=summary_id,
            summary=summary_model,
            detections=detection_models,
            annotated_video_url=annotated_video_url,
        )
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
        await file.close()


@router.get(
    "/video-summaries",
    response_model=list[VideoDetectionSummary],
    summary="List persisted video vehicle detection summaries",
)
def list_video_summaries(
    camera_id: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    skip: int = Query(default=0, ge=0),
    db: Database = Depends(get_db),
) -> list[VideoDetectionSummary]:
    """List persisted video detection summaries ordered by newest first."""
    query: dict[str, Any] = {}
    if camera_id:
        query["camera_id"] = camera_id.strip()

    cursor = (
        db[_COLLECTION_NAME]
        .find(query)
        .sort("created_at", DESCENDING)
        .skip(skip)
        .limit(limit)
    )
    return [_doc_to_summary(doc) for doc in cursor]


@router.get(
    "/video-summaries/{summary_id}",
    response_model=VideoDetectionResponse,
    summary="Get a persisted video detection summary and its detections",
)
def get_video_summary(
    summary_id: str,
    db: Database = Depends(get_db),
) -> VideoDetectionResponse:
    """Retrieve a single video detection summary and its detection records by summary_id."""
    doc = db[_COLLECTION_NAME].find_one({"summary_id": summary_id})
    if not doc:
        raise NotFoundException(f"Video detection summary '{summary_id}' not found")

    summary_model = _doc_to_summary(doc)
    detections = [VideoVehicleDetectionRecord(**item) for item in doc.get("detections", [])]
    return VideoDetectionResponse(
        summary_id=summary_model.summary_id,
        summary=summary_model,
        detections=detections,
        annotated_video_url=summary_model.annotated_video_url,
    )


@router.get(
    "/annotated-videos/{filename}",
    summary="Download an annotated output video",
)
def get_annotated_video(filename: str) -> FileResponse:
    """Serve an annotated MP4 output video by filename."""
    if Path(filename).name != filename or ".." in filename:
        raise AppException(
            message="Invalid annotated video filename",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="INVALID_FILENAME",
        )

    file_path = _get_output_dir() / filename
    if not file_path.is_file():
        raise NotFoundException(f"Annotated video '{filename}' not found")

    return FileResponse(path=file_path, media_type="video/mp4", filename=filename)
