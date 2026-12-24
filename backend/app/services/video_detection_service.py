"""YOLOv8 + OpenCV + ByteTrack vehicle detection and tracking service."""

from __future__ import annotations

import base64
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable
import uuid

try:  # Heavy ML deps are optional: light (Render free-tier) deploys run without them.
    import cv2
    import numpy as np
    import torch
    from ultralytics import YOLO

    ML_AVAILABLE = True
except ImportError:  # pragma: no cover - exercised on light deploys
    cv2 = None  # type: ignore[assignment]
    np = None  # type: ignore[assignment]
    torch = None  # type: ignore[assignment]
    YOLO = None  # type: ignore[assignment,misc]
    ML_AVAILABLE = False

from app.core.exceptions import AppException
from app.core.logging import get_logger

logger = get_logger(__name__)

# COCO class IDs for road vehicles
VEHICLE_CLASS_MAP: dict[int, str] = {
    2: "car",
    3: "motorcycle",
    5: "bus",
    7: "truck",
}
TARGET_VEHICLE_CLASSES: list[int] = list(VEHICLE_CLASS_MAP.keys())

# BGR colors per vehicle class for OpenCV annotations
_CLASS_COLORS_BGR: dict[str, tuple[int, int, int]] = {
    "car": (46, 204, 113),        # Emerald
    "motorcycle": (241, 196, 15), # Amber
    "bus": (52, 152, 219),        # Blue
    "truck": (231, 76, 60),       # Red
}

DEFAULT_MODEL_PATH = "yolov8n.pt"
DEFAULT_TRACKER_CONFIG = "bytetrack.yaml"


class VideoDetectionError(AppException):
    """Base exception for video detection and tracking failures."""

    def __init__(
        self,
        message: str,
        status_code: int = 400,
        error_code: str = "VIDEO_DETECTION_ERROR",
        details: Any | None = None,
    ) -> None:
        super().__init__(
            message=message,
            status_code=status_code,
            error_code=error_code,
            details=details,
        )


class InvalidVideoError(VideoDetectionError):
    """Raised when an input video file is missing, empty, corrupt, or unreadable."""

    def __init__(self, message: str, details: Any | None = None) -> None:
        super().__init__(
            message=message,
            status_code=400,
            error_code="INVALID_VIDEO",
            details=details,
        )


class VideoProcessingError(VideoDetectionError):
    """Raised when model inference or annotated video encoding fails."""

    def __init__(self, message: str, details: Any | None = None) -> None:
        super().__init__(
            message=message,
            status_code=500,
            error_code="VIDEO_PROCESSING_ERROR",
            details=details,
        )


@dataclass
class DetectionConfig:
    """Configuration options for the video detection pipeline."""

    model_path: str = DEFAULT_MODEL_PATH
    tracker_config: str = DEFAULT_TRACKER_CONFIG
    conf_threshold: float = 0.25
    iou_threshold: float = 0.45
    frame_stride: int = 1
    use_gpu: bool = False
    max_sample_frames: int = 0
    classes: list[int] = field(default_factory=lambda: list(TARGET_VEHICLE_CLASSES))


def resolve_execution_device(use_gpu: bool = False) -> tuple[str, str | None]:
    """Determine execution device ('cpu' by default, 'cuda' when available and requested).

    Returns:
        Tuple of (device_used, gpu_fallback_warning).
    """
    if not use_gpu:
        return "cpu", None

    if torch is not None and torch.cuda.is_available():
        return "cuda", None

    warning = (
        "GPU acceleration requested (use_gpu=True), but CUDA is unavailable. "
        "Falling back to CPU execution."
    )
    logger.warning(warning)
    return "cpu", warning


def calculate_road_occupancy(
    boxes_xyxy: list[tuple[float, float, float, float]],
    frame_width: int,
    frame_height: int,
) -> float:
    """Calculate approximate road occupancy as a ratio in [0.0, 1.0].

    Computes the sum of clipped vehicle bounding-box areas divided by total frame area,
    clamped to [0.0, 1.0] and rounded to 4 decimal places.
    """
    frame_area = float(frame_width * frame_height)
    if frame_area <= 0.0 or not boxes_xyxy:
        return 0.0

    total_box_area = 0.0
    for x1, y1, x2, y2 in boxes_xyxy:
        cx1 = max(0.0, min(float(frame_width), float(x1)))
        cy1 = max(0.0, min(float(frame_height), float(y1)))
        cx2 = max(0.0, min(float(frame_width), float(x2)))
        cy2 = max(0.0, min(float(frame_height), float(y2)))
        if cx2 > cx1 and cy2 > cy1:
            total_box_area += (cx2 - cx1) * (cy2 - cy1)

    ratio = min(1.0, max(0.0, total_box_area / frame_area))
    return round(ratio, 4)


def _draw_annotations(
    frame: np.ndarray,
    frame_detections: list[dict[str, Any]],
    frame_number: int,
    vehicle_count: int,
    road_occupancy: float,
) -> np.ndarray:
    """Draw bounding boxes, track IDs, class labels, confidence, and HUD overlay on a frame."""
    annotated = frame.copy()

    for det in frame_detections:
        bbox = det["bounding_box"]
        x1 = int(round(bbox["x1"]))
        y1 = int(round(bbox["y1"]))
        x2 = int(round(bbox["x2"]))
        y2 = int(round(bbox["y2"]))
        vehicle_class = det["vehicle_class"]
        track_id = det["vehicle_id"]
        conf = det["confidence"]

        color = _CLASS_COLORS_BGR.get(vehicle_class, (255, 255, 255))
        cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)

        id_part = f"#{track_id}" if track_id >= 0 else "#?"
        label = f"{id_part} {vehicle_class} {conf:.2f}"
        (text_w, text_h), baseline = cv2.getTextSize(
            label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1
        )
        label_y1 = max(0, y1 - text_h - baseline - 6)
        label_y2 = max(text_h + baseline + 6, y1)
        cv2.rectangle(
            annotated,
            (x1, label_y1),
            (x1 + text_w + 8, label_y2),
            color,
            -1,
        )
        cv2.putText(
            annotated,
            label,
            (x1 + 4, label_y2 - baseline - 3),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 0, 0),
            1,
            cv2.LINE_AA,
        )

    hud_text = (
        f"Frame: {frame_number} | Vehicles: {vehicle_count} | "
        f"Occupancy: {road_occupancy * 100:.1f}%"
    )
    cv2.rectangle(annotated, (8, 8), (470, 36), (15, 23, 42), -1)
    cv2.putText(
        annotated,
        hud_text,
        (14, 27),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (248, 250, 252),
        1,
        cv2.LINE_AA,
    )
    return annotated


def _encode_frame_base64(frame: np.ndarray) -> str:
    """Encode a BGR OpenCV frame as a base64 JPEG string."""
    ok, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
    if not ok:
        return ""
    return base64.b64encode(buf.tobytes()).decode("ascii")


def _open_video_writer(
    output_path: Path,
    fps: float,
    width: int,
    height: int,
) -> cv2.VideoWriter:
    """Open an OpenCV MP4 VideoWriter with codec fallback."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    for codec in ("mp4v", "avc1"):
        fourcc = cv2.VideoWriter_fourcc(*codec)
        writer = cv2.VideoWriter(str(output_path), fourcc, fps, (width, height))
        if writer.isOpened():
            return writer
        writer.release()

    raise VideoProcessingError(
        f"Failed to initialize MP4 VideoWriter for output path: {output_path}"
    )


def _require_ml() -> None:
    if not ML_AVAILABLE:
        raise VideoDetectionError(
            "Video detection ML dependencies (ultralytics/opencv/torch) are not "
            "installed on this deployment. Install backend/requirements.txt on a "
            "larger instance to enable YOLO video detection; the rest of the API "
            "runs in demo mode.",
            status_code=503,
            error_code="ML_NOT_AVAILABLE",
        )


class VideoDetectionService:
    """YOLOv8 + OpenCV + ByteTrack road video vehicle detection and tracking service."""

    def __init__(
        self,
        model_factory: Callable[[str], Any] | None = None,
    ) -> None:
        self._model_factory = model_factory or (lambda path: YOLO(path))

    def process_video(
        self,
        video_path: str | Path,
        camera_id: str,
        output_dir: str | Path,
        config: DetectionConfig | None = None,
        output_filename: str | None = None,
        start_timestamp: datetime | None = None,
    ) -> dict[str, Any]:
        """Run vehicle detection and ByteTrack tracking on a road video file.

        Args:
            video_path: Path to the input road video file.
            camera_id: Identifier of the source camera.
            output_dir: Directory where the annotated MP4 video will be written.
            config: Optional DetectionConfig (defaults to CPU, yolov8n.pt, ByteTrack).
            output_filename: Optional filename for the annotated MP4 output.
            start_timestamp: Optional UTC start timestamp for frame timestamps.

        Returns:
            Dictionary with keys:
              - "detections": list of per-detection dicts (`camera_id`, `frame_number`,
                `timestamp`, `vehicle_id`, `vehicle_class`, `confidence`, `bounding_box`,
                `vehicle_count`, `road_occupancy`).
              - "summary": summary dict (`camera_id`, `total_frames`, `processed_frames`,
                `fps`, `frame_width`, `frame_height`, `duration_seconds`,
                `unique_vehicle_count`, `unique_counts_by_class`, `total_detections`,
                `per_frame_counts`, `avg_road_occupancy`, `max_road_occupancy`,
                `device_requested`, `device_used`, `gpu_fallback_warning`,
                `model_name`, `annotated_video_path`, `sample_frames_base64`).

        Raises:
            InvalidVideoError: If the video file is missing, empty, corrupt, or unreadable.
            VideoProcessingError: If YOLO tracking or MP4 encoding fails.
        """
        cfg = config or DetectionConfig()
        src_path = Path(video_path)

        _require_ml()
        if not src_path.exists() or not src_path.is_file():
            raise InvalidVideoError(f"Video file does not exist: {src_path}")

        if src_path.stat().st_size == 0:
            raise InvalidVideoError(f"Video file is empty (0 bytes): {src_path.name}")

        if cfg.frame_stride < 1:
            raise VideoDetectionError("frame_stride must be >= 1")

        cap = cv2.VideoCapture(str(src_path))
        if not cap.isOpened():
            cap.release()
            raise InvalidVideoError(
                f"Unable to open video file (corrupt or unsupported format): {src_path.name}"
            )

        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        raw_fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        fps = raw_fps if raw_fps > 0.0 and not np.isnan(raw_fps) else 25.0

        if width <= 0 or height <= 0:
            cap.release()
            raise InvalidVideoError(
                f"Invalid video dimensions ({width}x{height}) in file: {src_path.name}"
            )

        device_used, gpu_warning = resolve_execution_device(cfg.use_gpu)
        device_requested = "cuda" if cfg.use_gpu else "cpu"

        out_dir = Path(output_dir)
        out_name = output_filename or f"annotated_{camera_id}_{uuid.uuid4().hex[:10]}.mp4"
        if not out_name.lower().endswith(".mp4"):
            out_name = f"{out_name}.mp4"
        out_path = out_dir / out_name

        base_ts = start_timestamp or datetime.now(timezone.utc)
        if base_ts.tzinfo is None:
            base_ts = base_ts.replace(tzinfo=timezone.utc)

        try:
            model = self._model_factory(cfg.model_path)
        except Exception as exc:
            cap.release()
            raise VideoProcessingError(
                f"Failed to load YOLOv8 model '{cfg.model_path}': {exc}"
            ) from exc

        writer: cv2.VideoWriter | None = None
        all_detections: list[dict[str, Any]] = []
        per_frame_counts: list[dict[str, Any]] = []
        unique_ids_overall: set[int] = set()
        unique_ids_by_class: dict[str, set[int]] = {
            name: set() for name in VEHICLE_CLASS_MAP.values()
        }
        occupancy_values: list[float] = []
        sample_frames_b64: list[str] = []

        total_frames = 0
        processed_frames = 0

        try:
            writer = _open_video_writer(out_path, fps, width, height)

            while True:
                ok, frame = cap.read()
                if not ok or frame is None:
                    break

                total_frames += 1
                if (total_frames - 1) % cfg.frame_stride != 0:
                    continue

                processed_frames += 1
                frame_ts = (
                    base_ts + timedelta(seconds=(total_frames - 1) / fps)
                ).isoformat()

                results = model.track(
                    source=frame,
                    tracker=cfg.tracker_config,
                    persist=True,
                    classes=cfg.classes,
                    conf=cfg.conf_threshold,
                    iou=cfg.iou_threshold,
                    device=device_used,
                    verbose=False,
                )

                frame_detections: list[dict[str, Any]] = []
                frame_boxes_xyxy: list[tuple[float, float, float, float]] = []
                class_counts_frame: dict[str, int] = {
                    name: 0 for name in VEHICLE_CLASS_MAP.values()
                }

                if results:
                    boxes = results[0].boxes
                    if boxes is not None and len(boxes) > 0:
                        xyxy_list = boxes.xyxy.cpu().tolist()
                        cls_list = boxes.cls.cpu().tolist()
                        conf_list = boxes.conf.cpu().tolist()
                        id_list = (
                            boxes.id.cpu().tolist()
                            if boxes.id is not None
                            else [-1] * len(xyxy_list)
                        )

                        for xyxy, cls_id, conf_val, track_id in zip(
                            xyxy_list, cls_list, conf_list, id_list
                        ):
                            cls_int = int(cls_id)
                            vehicle_class = VEHICLE_CLASS_MAP.get(cls_int)
                            if vehicle_class is None:
                                continue

                            x1, y1, x2, y2 = [round(float(v), 2) for v in xyxy]
                            tid = int(track_id) if track_id is not None else -1
                            conf_rounded = round(float(conf_val), 4)

                            frame_boxes_xyxy.append((x1, y1, x2, y2))
                            class_counts_frame[vehicle_class] += 1

                            if tid >= 0:
                                unique_ids_overall.add(tid)
                                unique_ids_by_class[vehicle_class].add(tid)

                            frame_detections.append(
                                {
                                    "camera_id": camera_id,
                                    "frame_number": total_frames,
                                    "timestamp": frame_ts,
                                    "vehicle_id": tid,
                                    "vehicle_class": vehicle_class,
                                    "confidence": conf_rounded,
                                    "bounding_box": {
                                        "x1": x1,
                                        "y1": y1,
                                        "x2": x2,
                                        "y2": y2,
                                        "width": round(max(0.0, x2 - x1), 2),
                                        "height": round(max(0.0, y2 - y1), 2),
                                    },
                                }
                            )

                vehicle_count = len(frame_detections)
                road_occupancy = calculate_road_occupancy(
                    frame_boxes_xyxy, width, height
                )
                occupancy_values.append(road_occupancy)

                for det in frame_detections:
                    det["vehicle_count"] = vehicle_count
                    det["road_occupancy"] = road_occupancy
                    all_detections.append(det)

                per_frame_counts.append(
                    {
                        "frame_number": total_frames,
                        "timestamp": frame_ts,
                        "vehicle_count": vehicle_count,
                        "road_occupancy": road_occupancy,
                        "counts_by_class": class_counts_frame,
                    }
                )

                annotated_frame = _draw_annotations(
                    frame=frame,
                    frame_detections=frame_detections,
                    frame_number=total_frames,
                    vehicle_count=vehicle_count,
                    road_occupancy=road_occupancy,
                )
                writer.write(annotated_frame)

                if (
                    cfg.max_sample_frames > 0
                    and len(sample_frames_b64) < cfg.max_sample_frames
                ):
                    encoded = _encode_frame_base64(annotated_frame)
                    if encoded:
                        sample_frames_b64.append(encoded)

        except VideoDetectionError:
            raise
        except Exception as exc:
            raise VideoProcessingError(
                f"Error processing video '{src_path.name}': {exc}"
            ) from exc
        finally:
            cap.release()
            if writer is not None:
                writer.release()

        if total_frames == 0:
            if out_path.exists():
                out_path.unlink(missing_ok=True)
            raise InvalidVideoError(
                f"Video file contains 0 readable frames: {src_path.name}"
            )

        avg_occ = (
            round(sum(occupancy_values) / len(occupancy_values), 4)
            if occupancy_values
            else 0.0
        )
        max_occ = round(max(occupancy_values), 4) if occupancy_values else 0.0

        summary: dict[str, Any] = {
            "camera_id": camera_id,
            "total_frames": total_frames,
            "processed_frames": processed_frames,
            "fps": round(fps, 2),
            "frame_width": width,
            "frame_height": height,
            "duration_seconds": round(total_frames / fps, 2),
            "unique_vehicle_count": len(unique_ids_overall),
            "unique_counts_by_class": {
                cls_name: len(ids) for cls_name, ids in unique_ids_by_class.items()
            },
            "total_detections": len(all_detections),
            "per_frame_counts": per_frame_counts,
            "avg_road_occupancy": avg_occ,
            "max_road_occupancy": max_occ,
            "device_requested": device_requested,
            "device_used": device_used,
            "gpu_fallback_warning": gpu_warning,
            "model_name": cfg.model_path,
            "annotated_video_path": str(out_path),
            "sample_frames_base64": sample_frames_b64,
        }

        logger.info(
            "Processed video %s for camera %s: frames=%d, unique_vehicles=%d, device=%s",
            src_path.name,
            camera_id,
            total_frames,
            summary["unique_vehicle_count"],
            device_used,
        )

        return {
            "detections": all_detections,
            "summary": summary,
        }


video_detection_service = VideoDetectionService()
