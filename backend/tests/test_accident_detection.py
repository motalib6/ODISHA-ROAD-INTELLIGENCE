"""Tests for the AI Road Accident Candidate Detection Service and API."""

from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient
from pymongo.database import Database

from app.core.config import settings
from app.services import accident_detection_service as ads_module
from app.services.accident_detection_service import (
    AccidentDetectionConfig,
    TrackObservation,
    accident_detection_service,
    analyze_tracks_for_candidates,
)


def _create_tiny_mp4(path: Path, num_frames: int = 8, width: int = 320, height: int = 240) -> Path:
    """Create a valid minimal MP4 video file using OpenCV for testing."""
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(path), fourcc, 10.0, (width, height))
    assert writer.isOpened(), f"Failed to open VideoWriter for {path}"
    try:
        for i in range(num_frames):
            frame = np.zeros((height, width, 3), dtype=np.uint8)
            cv2.rectangle(frame, (20 + i * 8, 90), (90 + i * 8, 150), (0, 200, 100), -1)
            writer.write(frame)
    finally:
        writer.release()
    return path


def _obs(
    frame: int,
    t: float,
    vid: int,
    vclass: str,
    bbox: tuple[float, float, float, float],
) -> TrackObservation:
    return TrackObservation(
        frame_number=frame,
        time_sec=t,
        timestamp=f"2026-12-02T08:00:{int(t):02d}+00:00",
        vehicle_id=vid,
        vehicle_class=vclass,
        confidence=0.90,
        bbox=bbox,
    )


def test_normal_traffic_and_gradual_stop_produce_zero_candidates() -> None:
    """Safety invariant: steady traffic and normal gradual stops never trigger accident candidates."""
    # Vehicle 1: steady cruising at 100 px/s
    # Vehicle 2: gradual deceleration to a smooth stop over 4.0 seconds (gentle decel ~25 px/s^2)
    tracks: dict[int, list[TrackObservation]] = {1: [], 2: []}
    dt = 0.2
    x1 = 50.0
    x2 = 200.0
    v2 = 80.0
    for i in range(25):
        t = i * dt
        x1 += 100.0 * dt
        tracks[1].append(_obs(i + 1, t, 1, "car", (x1, 100.0, x1 + 60.0, 140.0)))

        # Gentle decel: -20 px/s^2 until stopped
        v2 = max(0.0, v2 - 20.0 * dt)
        x2 += v2 * dt
        tracks[2].append(_obs(i + 1, t, 2, "car", (x2, 220.0, x2 + 60.0, 260.0)))

    candidates = analyze_tracks_for_candidates(tracks, AccidentDetectionConfig())
    assert candidates == []


def test_multi_signal_collision_candidate() -> None:
    """Approaching vehicles with bbox overlap and post-contact sudden stop trigger possible_collision."""
    tracks: dict[int, list[TrackObservation]] = {1: [], 2: []}
    dt = 0.2
    # Pre-contact: vehicle 1 moves right, vehicle 2 moves left, collide at t=1.0s (frame 6)
    for i in range(15):
        t = i * dt
        if i <= 5:
            x1 = 100.0 + i * 32.0  # 160 px/s -> reaches 260
            x2 = 420.0 - i * 32.0  # 160 px/s -> reaches 260
        else:
            # Abrupt stop at collision point with bbox overlap
            x1 = 260.0
            x2 = 268.0
        tracks[1].append(_obs(i + 1, t, 1, "car", (x1, 120.0, x1 + 70.0, 170.0)))
        tracks[2].append(_obs(i + 1, t, 2, "car", (x2, 122.0, x2 + 70.0, 172.0)))

    candidates = analyze_tracks_for_candidates(tracks, AccidentDetectionConfig())
    collision_cands = [c for c in candidates if c["incident_candidate_type"] == "possible_collision"]
    assert len(collision_cands) >= 1
    cand = collision_cands[0]
    assert cand["verification_status"] == "PENDING"
    assert set(cand["involved_vehicle_ids"]) == {1, 2}
    assert 0.05 <= cand["confidence_score"] <= 0.95
    assert len(cand["signals_triggered"]) >= 2


def test_multi_signal_stopped_or_fallen_vehicle_candidate() -> None:
    """Abrupt deceleration + aspect-ratio shift + sustained stop triggers stopped_or_fallen_vehicle."""
    tracks: dict[int, list[TrackObservation]] = {7: []}
    dt = 0.2
    for i in range(18):
        t = i * dt
        if i <= 4:
            # Moving motorcycle upright (w=30, h=60 -> aspect=0.5)
            x = 100.0 + i * 35.0  # 175 px/s
            bbox = (x, 120.0, x + 30.0, 180.0)
        else:
            # Sudden stop + fallen on side (w=65, h=28 -> aspect ~2.32)
            bbox = (240.0, 150.0, 305.0, 178.0)
        tracks[7].append(_obs(i + 1, t, 7, "motorcycle", bbox))

    candidates = analyze_tracks_for_candidates(tracks, AccidentDetectionConfig())
    fallen_cands = [c for c in candidates if c["incident_candidate_type"] == "stopped_or_fallen_vehicle"]
    assert len(fallen_cands) >= 1
    assert fallen_cands[0]["verification_status"] == "PENDING"
    assert 7 in fallen_cands[0]["involved_vehicle_ids"]


def test_multi_signal_suspicious_movement_pattern_candidate() -> None:
    """Erratic lateral swerving / heading reversals trigger suspicious_movement_pattern."""
    tracks: dict[int, list[TrackObservation]] = {9: []}
    dt = 0.2
    y_offsets = [0.0, 45.0, -45.0, 50.0, -50.0, 45.0, -45.0, 40.0, -40.0, 35.0]
    for i, dy in enumerate(y_offsets):
        t = i * dt
        x = 100.0 + i * 25.0
        y = 150.0 + dy
        tracks[9].append(_obs(i + 1, t, 9, "car", (x, y, x + 60.0, y + 40.0)))

    candidates = analyze_tracks_for_candidates(tracks, AccidentDetectionConfig())
    swerve_cands = [c for c in candidates if c["incident_candidate_type"] == "suspicious_movement_pattern"]
    assert len(swerve_cands) >= 1
    assert swerve_cands[0]["verification_status"] == "PENDING"
    assert 9 in swerve_cands[0]["involved_vehicle_ids"]


def test_analyze_video_upload_validation_and_missing_gps(
    client: TestClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Upload endpoint validates extension, empty, oversize (413), corrupt (400), and missing GPS."""
    monkeypatch.setattr(settings, "ACCIDENT_EVIDENCE_DIR", str(tmp_path / "evidence"))

    # Unsupported extension -> 400
    resp_ext = client.post(
        "/api/v1/accidents/analyze-video",
        data={"camera_id": "CAM-BBSR-001"},
        files={"file": ("clip.txt", b"hello", "text/plain")},
    )
    assert resp_ext.status_code == 400
    assert resp_ext.json()["error_code"] == "UNSUPPORTED_MEDIA_FORMAT"

    # Empty file -> 400
    resp_empty = client.post(
        "/api/v1/accidents/analyze-video",
        data={"camera_id": "CAM-BBSR-001"},
        files={"file": ("empty.mp4", b"", "video/mp4")},
    )
    assert resp_empty.status_code == 400
    assert resp_empty.json()["error_code"] == "EMPTY_FILE"

    # Oversize -> 413
    monkeypatch.setattr(settings, "VIDEO_UPLOAD_MAX_SIZE_MB", 1)
    resp_large = client.post(
        "/api/v1/accidents/analyze-video",
        data={"camera_id": "CAM-BBSR-001"},
        files={"file": ("huge.mp4", b"0" * (1024 * 1024 + 64), "video/mp4")},
    )
    assert resp_large.status_code == 413
    assert resp_large.json()["error_code"] == "FILE_TOO_LARGE"

    # Unregistered camera without lat/lon -> 400 MISSING_GPS_COORDINATES
    tiny_mp4 = _create_tiny_mp4(tmp_path / "sample.mp4")
    with tiny_mp4.open("rb") as fh:
        resp_gps = client.post(
            "/api/v1/accidents/analyze-video",
            data={"camera_id": "CAM-UNREGISTERED-999"},
            files={"file": ("sample.mp4", fh, "video/mp4")},
        )
    assert resp_gps.status_code == 400
    assert resp_gps.json()["error_code"] == "MISSING_GPS_COORDINATES"

    # Corrupt MP4 -> 400 INVALID_VIDEO
    resp_corrupt = client.post(
        "/api/v1/accidents/analyze-video",
        data={"camera_id": "CAM-BBSR-001"},
        files={"file": ("corrupt.mp4", b"not-a-valid-video-stream", "video/mp4")},
    )
    assert resp_corrupt.status_code == 400
    assert resp_corrupt.json()["error_code"] == "INVALID_VIDEO"


def test_analyze_video_persists_pending_candidate_verify_reject_and_evidence_download(
    client: TestClient,
    mock_db: Database,
    operator_headers: dict[str, str],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """POST /accidents/analyze-video persists PENDING candidates, supports human verify/reject, and serves evidence MP4."""
    evidence_dir = tmp_path / "evidence"
    monkeypatch.setattr(settings, "ACCIDENT_EVIDENCE_DIR", str(evidence_dir))
    sample_mp4 = _create_tiny_mp4(tmp_path / "road_incident.mp4", num_frames=8)

    def _fake_analyze_video(
        video_path: str | Path,
        camera_id: str,
        out_dir: str | Path,
        config: AccidentDetectionConfig | None = None,
    ) -> dict[str, Any]:
        out_path = Path(out_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        ev_file_1 = "evidence_inc-test001.mp4"
        ev_file_2 = "evidence_inc-test002.mp4"
        _create_tiny_mp4(out_path / ev_file_1, num_frames=5)
        _create_tiny_mp4(out_path / ev_file_2, num_frames=5)
        return {
            "camera_id": camera_id,
            "total_frames": 8,
            "processed_frames": 8,
            "fps": 10.0,
            "device_requested": "cpu",
            "device_used": "cpu",
            "gpu_fallback_warning": None,
            "candidates_detected": 2,
            "verification_required": True,
            "limitations_summary": "Uncalibrated baseline.",
            "candidates": [
                {
                    "incident_id": "inc-test001",
                    "camera_id": camera_id,
                    "timestamp": "2026-12-02T08:00:01+00:00",
                    "incident_candidate_type": "possible_collision",
                    "confidence_score": 0.72,
                    "evidence_reference": ev_file_1,
                    "evidence_path": str(out_path / ev_file_1),
                    "verification_status": "PENDING",
                    "signals_triggered": ["bbox_overlap_iou", "post_contact_sudden_stop"],
                    "involved_vehicle_ids": [1, 2],
                    "frame_window": {"start_frame": 1, "peak_frame": 4, "end_frame": 8},
                    "limitations": ["Uncalibrated heuristic baseline."],
                },
                {
                    "incident_id": "inc-test002",
                    "camera_id": camera_id,
                    "timestamp": "2026-12-02T08:00:02+00:00",
                    "incident_candidate_type": "suspicious_movement_pattern",
                    "confidence_score": 0.54,
                    "evidence_reference": ev_file_2,
                    "evidence_path": str(out_path / ev_file_2),
                    "verification_status": "PENDING",
                    "signals_triggered": ["lateral_swerving"],
                    "involved_vehicle_ids": [3],
                    "frame_window": {"start_frame": 1, "peak_frame": 5, "end_frame": 8},
                    "limitations": ["Uncalibrated heuristic baseline."],
                },
            ],
        }

    monkeypatch.setattr(accident_detection_service, "analyze_video", _fake_analyze_video)

    with sample_mp4.open("rb") as fh:
        resp = client.post(
            "/api/v1/accidents/analyze-video",
            data={"camera_id": "CAM-BBSR-001", "frame_stride": "1"},
            files={"file": ("road_incident.mp4", fh, "video/mp4")},
        )

    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["verification_required"] is True
    assert body["candidates_detected"] == 2

    for cand in body["candidates"]:
        assert cand["verification_status"] == "PENDING"
        assert cand["incident_id"].startswith("inc-")
        assert cand["camera_id"] == "CAM-BBSR-001"
        assert cand["evidence_reference"].endswith(".mp4")
        assert cand["gps_coordinates"]["latitude"] > 0

        # Persisted in MongoDB accidents collection as pending, ai_engine
        db_doc = mock_db["accidents"].find_one({"incident_id": cand["incident_id"]})
        assert db_doc is not None
        assert db_doc["status"] == "pending"
        assert db_doc["source"] == "ai_engine"

    # Human verification: verify inc-test001, reject inc-test002
    verify_resp = client.post(
        "/api/v1/accidents/inc-test001/verify",
        json={"notes": "Confirmed collision on CCTV clip"},
        headers=operator_headers,
    )
    assert verify_resp.status_code == 200
    assert verify_resp.json()["status"] == "verified"

    reject_resp = client.post(
        "/api/v1/accidents/inc-test002/reject",
        json={"notes": "False positive swerve"},
        headers=operator_headers,
    )
    assert reject_resp.status_code == 200
    assert reject_resp.json()["status"] == "rejected"

    # Evidence download endpoint
    ev_url = body["candidates"][0]["evidence_url"]
    dl_resp = client.get(ev_url)
    assert dl_resp.status_code == 200
    assert dl_resp.headers["content-type"].startswith("video/mp4")
    downloaded = tmp_path / "dl_evidence.mp4"
    downloaded.write_bytes(dl_resp.content)
    cap = cv2.VideoCapture(str(downloaded))
    assert cap.isOpened()
    assert int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) == 5
    cap.release()

    # Missing evidence -> 404
    assert client.get("/api/v1/accidents/evidence/missing_clip.mp4").status_code == 404
