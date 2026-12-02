"""Tests for YOLOv8 + OpenCV + ByteTrack video vehicle detection pipeline and API."""

from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient
from pymongo.database import Database

from app.core.config import settings
from app.services import video_detection_service as vds_module
from app.services.video_detection_service import (
    DetectionConfig,
    InvalidVideoError,
    calculate_road_occupancy,
    resolve_execution_device,
    video_detection_service,
)


def _create_tiny_mp4(path: Path, num_frames: int = 4, width: int = 320, height: int = 240) -> Path:
    """Create a valid minimal MP4 video file using OpenCV for testing."""
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(path), fourcc, 10.0, (width, height))
    assert writer.isOpened(), f"Failed to open VideoWriter for {path}"
    try:
        for i in range(num_frames):
            frame = np.zeros((height, width, 3), dtype=np.uint8)
            cv2.rectangle(frame, (20 + i * 10, 80), (100 + i * 10, 150), (0, 200, 100), -1)
            writer.write(frame)
    finally:
        writer.release()
    return path


def test_resolve_execution_device_cpu_default_and_gpu_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """CPU is used by default; use_gpu=True falls back to CPU with warning when CUDA unavailable."""
    device, warning = resolve_execution_device(use_gpu=False)
    assert device == "cpu"
    assert warning is None

    monkeypatch.setattr(vds_module.torch.cuda, "is_available", lambda: False)
    device_gpu_unavail, warning_unavail = resolve_execution_device(use_gpu=True)
    assert device_gpu_unavail == "cpu"
    assert warning_unavail is not None
    assert "Falling back to CPU" in warning_unavail

    monkeypatch.setattr(vds_module.torch.cuda, "is_available", lambda: True)
    device_gpu_avail, warning_avail = resolve_execution_device(use_gpu=True)
    assert device_gpu_avail == "cuda"
    assert warning_avail is None


def test_calculate_road_occupancy_bounds() -> None:
    """Road occupancy computes clipped area ratio in [0.0, 1.0]."""
    assert calculate_road_occupancy([], 640, 480) == 0.0
    # 100x100 box in 200x200 frame => 0.25
    assert calculate_road_occupancy([(0, 0, 100, 100)], 200, 200) == 0.25
    # Overlapping/oversized boxes clamp to 1.0
    assert calculate_road_occupancy([(-50, -50, 500, 500)], 200, 200) == 1.0


def test_service_rejects_missing_and_corrupt_video(tmp_path: Path) -> None:
    """VideoDetectionService raises InvalidVideoError for missing or corrupt videos."""
    missing = tmp_path / "missing.mp4"
    with pytest.raises(InvalidVideoError):
        video_detection_service.process_video(missing, "CAM-TEST-01", tmp_path)

    corrupt = tmp_path / "corrupt.mp4"
    corrupt.write_bytes(b"not-a-real-mp4-stream-1234567890")
    with pytest.raises(InvalidVideoError):
        video_detection_service.process_video(corrupt, "CAM-TEST-01", tmp_path)


def test_video_upload_validation_errors(
    client: TestClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Upload endpoint rejects unsupported extensions, bad content-types, empty files, and oversized files."""
    monkeypatch.setattr(settings, "VIDEO_OUTPUT_DIR", str(tmp_path / "outputs"))

    # Unsupported extension -> 400
    resp_ext = client.post(
        "/api/v1/vehicles/detect-video",
        data={"camera_id": "CAM-BBSR-001"},
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert resp_ext.status_code == 400
    assert resp_ext.json()["error_code"] == "UNSUPPORTED_MEDIA_FORMAT"

    # Invalid content-type with valid extension -> 400
    resp_ct = client.post(
        "/api/v1/vehicles/detect-video",
        data={"camera_id": "CAM-BBSR-001"},
        files={"file": ("road.mp4", b"fake-bytes", "text/plain")},
    )
    assert resp_ct.status_code == 400
    assert resp_ct.json()["error_code"] == "INVALID_CONTENT_TYPE"

    # Empty file -> 400
    resp_empty = client.post(
        "/api/v1/vehicles/detect-video",
        data={"camera_id": "CAM-BBSR-001"},
        files={"file": ("empty.mp4", b"", "video/mp4")},
    )
    assert resp_empty.status_code == 400
    assert resp_empty.json()["error_code"] == "EMPTY_FILE"

    # Oversized file -> 413
    monkeypatch.setattr(settings, "VIDEO_UPLOAD_MAX_SIZE_MB", 1)
    oversized_payload = b"0" * (1024 * 1024 + 64)
    resp_large = client.post(
        "/api/v1/vehicles/detect-video",
        data={"camera_id": "CAM-BBSR-001"},
        files={"file": ("huge.mp4", oversized_payload, "video/mp4")},
    )
    assert resp_large.status_code == 413
    assert resp_large.json()["error_code"] == "FILE_TOO_LARGE"


def test_corrupt_video_upload_returns_400(
    client: TestClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Uploading corrupt bytes with .mp4 extension returns 400 INVALID_VIDEO."""
    monkeypatch.setattr(settings, "VIDEO_OUTPUT_DIR", str(tmp_path / "outputs"))

    resp = client.post(
        "/api/v1/vehicles/detect-video",
        data={"camera_id": "CAM-BBSR-001"},
        files={"file": ("corrupt.mp4", b"corrupt-mp4-data-xyz", "video/mp4")},
    )
    assert resp.status_code == 400
    assert resp.json()["error_code"] == "INVALID_VIDEO"


def test_detect_video_schema_mongodb_persistence_and_download(
    client: TestClient,
    mock_db: Database,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Full endpoint flow validates schema, persists MongoDB summary, and serves annotated MP4."""
    output_dir = tmp_path / "annotated_outputs"
    monkeypatch.setattr(settings, "VIDEO_OUTPUT_DIR", str(output_dir))

    sample_mp4 = _create_tiny_mp4(tmp_path / "input_road.mp4", num_frames=3)

    def _fake_process_video(
        video_path: str | Path,
        camera_id: str,
        out_dir: str | Path,
        config: DetectionConfig | None = None,
        output_filename: str | None = None,
    ) -> dict[str, Any]:
        cfg = config or DetectionConfig()
        out_path = Path(out_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        target_video = out_path / (output_filename or "test_annotated.mp4")
        _create_tiny_mp4(target_video, num_frames=3)

        device_used = "cpu"
        warning = (
            "GPU acceleration requested (use_gpu=True), but CUDA is unavailable. Falling back to CPU execution."
            if cfg.use_gpu
            else None
        )
        detections = [
            {
                "camera_id": camera_id,
                "frame_number": 1,
                "timestamp": "2026-12-02T08:00:00+00:00",
                "vehicle_id": 1,
                "vehicle_class": "car",
                "confidence": 0.91,
                "bounding_box": {
                    "x1": 20.0,
                    "y1": 80.0,
                    "x2": 100.0,
                    "y2": 150.0,
                    "width": 80.0,
                    "height": 70.0,
                },
                "vehicle_count": 1,
                "road_occupancy": 0.0729,
            },
            {
                "camera_id": camera_id,
                "frame_number": 2,
                "timestamp": "2026-12-02T08:00:00.100000+00:00",
                "vehicle_id": 1,
                "vehicle_class": "car",
                "confidence": 0.93,
                "bounding_box": {
                    "x1": 30.0,
                    "y1": 80.0,
                    "x2": 110.0,
                    "y2": 150.0,
                    "width": 80.0,
                    "height": 70.0,
                },
                "vehicle_count": 1,
                "road_occupancy": 0.0729,
            },
        ]
        summary = {
            "camera_id": camera_id,
            "total_frames": 3,
            "processed_frames": 3,
            "fps": 10.0,
            "frame_width": 320,
            "frame_height": 240,
            "duration_seconds": 0.3,
            "unique_vehicle_count": 1,
            "unique_counts_by_class": {"car": 1, "motorcycle": 0, "bus": 0, "truck": 0},
            "total_detections": 2,
            "per_frame_counts": [
                {
                    "frame_number": 1,
                    "timestamp": "2026-12-02T08:00:00+00:00",
                    "vehicle_count": 1,
                    "road_occupancy": 0.0729,
                    "counts_by_class": {"car": 1, "motorcycle": 0, "bus": 0, "truck": 0},
                },
                {
                    "frame_number": 2,
                    "timestamp": "2026-12-02T08:00:00.100000+00:00",
                    "vehicle_count": 1,
                    "road_occupancy": 0.0729,
                    "counts_by_class": {"car": 1, "motorcycle": 0, "bus": 0, "truck": 0},
                },
            ],
            "avg_road_occupancy": 0.0486,
            "max_road_occupancy": 0.0729,
            "device_requested": "cuda" if cfg.use_gpu else "cpu",
            "device_used": device_used,
            "gpu_fallback_warning": warning,
            "model_name": cfg.model_path,
            "annotated_video_path": str(target_video),
            "sample_frames_base64": [],
        }
        return {"detections": detections, "summary": summary}

    monkeypatch.setattr(video_detection_service, "process_video", _fake_process_video)

    with sample_mp4.open("rb") as fh:
        resp = client.post(
            "/api/v1/vehicles/detect-video",
            data={"camera_id": "CAM-BBSR-001", "use_gpu": "true", "frame_stride": "1"},
            files={"file": ("input_road.mp4", fh, "video/mp4")},
        )

    assert resp.status_code == 200, resp.text
    body = resp.json()
    summary_id = body["summary_id"]
    assert summary_id.startswith("vid-")
    assert body["annotated_video_url"].startswith("/api/v1/vehicles/annotated-videos/")

    # Validate required detection record fields
    assert len(body["detections"]) == 2
    required_det_keys = {
        "camera_id",
        "frame_number",
        "timestamp",
        "vehicle_id",
        "vehicle_class",
        "confidence",
        "bounding_box",
        "vehicle_count",
        "road_occupancy",
    }
    for record in body["detections"]:
        assert required_det_keys.issubset(record.keys())
        assert record["camera_id"] == "CAM-BBSR-001"
        assert 0.0 <= record["confidence"] <= 1.0
        assert 0.0 <= record["road_occupancy"] <= 1.0

    # Validate GPU fallback fields
    assert body["summary"]["device_requested"] == "cuda"
    assert body["summary"]["device_used"] == "cpu"
    assert body["summary"]["gpu_fallback_warning"] is not None

    # Verify MongoDB persistence directly
    stored_doc = mock_db["video_detection_summaries"].find_one({"summary_id": summary_id})
    assert stored_doc is not None
    assert stored_doc["camera_id"] == "CAM-BBSR-001"
    assert stored_doc["unique_vehicle_count"] == 1

    # List summaries endpoint
    list_resp = client.get("/api/v1/vehicles/video-summaries?camera_id=CAM-BBSR-001")
    assert list_resp.status_code == 200
    summaries = list_resp.json()
    assert any(item["summary_id"] == summary_id for item in summaries)

    # Get summary detail endpoint
    detail_resp = client.get(f"/api/v1/vehicles/video-summaries/{summary_id}")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["summary_id"] == summary_id
    assert len(detail_resp.json()["detections"]) == 2

    # Missing summary -> 404
    missing_summary = client.get("/api/v1/vehicles/video-summaries/vid-doesnotexist")
    assert missing_summary.status_code == 404

    # Annotated video download endpoint
    dl_resp = client.get(body["annotated_video_url"])
    assert dl_resp.status_code == 200
    assert dl_resp.headers["content-type"].startswith("video/mp4")
    assert len(dl_resp.content) > 0

    downloaded_path = tmp_path / "downloaded.mp4"
    downloaded_path.write_bytes(dl_resp.content)
    cap = cv2.VideoCapture(str(downloaded_path))
    assert cap.isOpened()
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    assert frame_count == 3

    # Missing annotated video -> 404
    missing_vid = client.get("/api/v1/vehicles/annotated-videos/nonexistent.mp4")
    assert missing_vid.status_code == 404
