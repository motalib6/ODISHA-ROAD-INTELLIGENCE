"""AI-based Road Accident Candidate Detection Service (YOLOv8 + ByteTrack + Temporal Analysis).

IMPORTANT: This module implements an uncalibrated heuristic baseline for road accident
candidate detection. A single YOLO detection or normal vehicle stop is NEVER treated as
proof of an accident. All emitted candidates require human-in-the-loop verification
(`verification_status="PENDING"`) before any emergency escalation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import math
from pathlib import Path
from typing import Any, Callable
import uuid

try:  # Optional heavy deps (see video_detection_service.ML_AVAILABLE).
    import cv2
    import numpy as np
except ImportError:  # pragma: no cover - light deploys
    cv2 = None  # type: ignore[assignment]
    np = None  # type: ignore[assignment]

from app.core.logging import get_logger
from app.services.video_detection_service import (
    DEFAULT_MODEL_PATH,
    DEFAULT_TRACKER_CONFIG,
    InvalidVideoError,
    TARGET_VEHICLE_CLASSES,
    VEHICLE_CLASS_MAP,
    VideoDetectionError,
    VideoProcessingError,
    ML_AVAILABLE,
    _open_video_writer,
    resolve_execution_device,
)

logger = get_logger(__name__)

CANDIDATE_TYPES = (
    "possible_collision",
    "sudden_abnormal_deceleration",
    "stopped_or_fallen_vehicle",
    "suspicious_movement_pattern",
)

BASELINE_LIMITATIONS: list[str] = [
    "Heuristic pixel-space kinematics (px/s, px/s^2) without camera homography or metric calibration.",
    "Uncalibrated multi-signal confidence score (0..1); not a calibrated probability of an accident.",
    "Occlusions, low-light, heavy rain, or ByteTrack ID switches may cause missed or split tracks.",
    "Requires human operator verification (verification_status='PENDING') before any emergency action.",
]

LIMITATIONS_SUMMARY = (
    "Baseline pixel-space multi-signal heuristic (YOLOv8 + ByteTrack). "
    "Confidence scores are uncalibrated; all candidates require human verification."
)


@dataclass
class TrackObservation:
    """Single-frame observation for a tracked vehicle."""

    frame_number: int
    time_sec: float
    timestamp: str
    vehicle_id: int
    vehicle_class: str
    confidence: float
    bbox: tuple[float, float, float, float]  # (x1, y1, x2, y2)

    @property
    def centroid(self) -> tuple[float, float]:
        x1, y1, x2, y2 = self.bbox
        return ((x1 + x2) * 0.5, (y1 + y2) * 0.5)

    @property
    def width(self) -> float:
        return max(0.0, self.bbox[2] - self.bbox[0])

    @property
    def height(self) -> float:
        return max(0.0, self.bbox[3] - self.bbox[1])

    @property
    def aspect_ratio(self) -> float:
        return self.width / max(self.height, 1.0)

    @property
    def diagonal(self) -> float:
        return math.hypot(self.width, self.height)


@dataclass
class AccidentDetectionConfig:
    """Configuration for YOLOv8 + ByteTrack + temporal accident candidate analysis."""

    model_path: str = DEFAULT_MODEL_PATH
    tracker_config: str = DEFAULT_TRACKER_CONFIG
    conf_threshold: float = 0.25
    iou_threshold: float = 0.45
    frame_stride: int = 1
    use_gpu: bool = False
    classes: list[int] = field(default_factory=lambda: list(TARGET_VEHICLE_CLASSES))

    # Kinematic & temporal thresholds (pixel-space baseline)
    min_moving_speed_px_s: float = 25.0
    stop_speed_px_s: float = 12.0
    sudden_decel_threshold_px_s2: float = 120.0
    sudden_speed_drop_ratio: float = 0.60
    decel_window_sec: float = 1.2

    # Collision thresholds
    collision_iou_threshold: float = 0.08
    collision_proximity_norm: float = 0.85

    # Stopped / fallen vehicle thresholds
    stationary_window_sec: float = 1.5
    min_stationary_obs: int = 3
    aspect_ratio_shift_threshold: float = 0.40

    # Suspicious movement / swerve thresholds
    swerve_angle_rad: float = 0.55
    min_heading_reversals: int = 2
    swerve_window_sec: float = 3.0

    # Context & evidence clip settings
    disruption_radius_px: float = 220.0
    evidence_padding_sec: float = 1.5


def compute_bbox_iou(
    box_a: tuple[float, float, float, float],
    box_b: tuple[float, float, float, float],
) -> float:
    """Compute Intersection-over-Union (IoU) for two (x1, y1, x2, y2) boxes."""
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b
    ix1 = max(ax1, bx1)
    iy1 = max(ay1, by1)
    ix2 = min(ax2, bx2)
    iy2 = min(ay2, by2)
    if ix2 <= ix1 or iy2 <= iy1:
        return 0.0
    inter = (ix2 - ix1) * (iy2 - iy1)
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = area_a + area_b - inter
    if union <= 0.0:
        return 0.0
    return inter / union


def _angle_diff_rad(a1: float, a2: float) -> float:
    """Return smallest unsigned angular difference in [0, pi]."""
    diff = (a2 - a1 + math.pi) % (2.0 * math.pi) - math.pi
    return abs(diff)


def _signed_angle_diff_rad(a1: float, a2: float) -> float:
    """Return signed angular difference in [-pi, pi]."""
    return (a2 - a1 + math.pi) % (2.0 * math.pi) - math.pi


@dataclass
class _TrackKinematics:
    """Derived per-step kinematics for a single tracked vehicle."""

    obs: list[TrackObservation]
    speeds: list[float]          # len == len(obs), speeds[0] = 0 or speeds[1]
    accels: list[float]          # len == len(obs)
    headings: list[float | None] # len == len(obs)


def _compute_track_kinematics(
    obs_list: list[TrackObservation],
    min_motion_px: float = 2.0,
) -> _TrackKinematics:
    """Compute per-observation speed (px/s), acceleration (px/s^2), and heading (rad)."""
    ordered = sorted(obs_list, key=lambda o: o.frame_number)
    n = len(ordered)
    speeds = [0.0] * n
    accels = [0.0] * n
    headings: list[float | None] = [None] * n

    for i in range(1, n):
        dt = max(1e-3, ordered[i].time_sec - ordered[i - 1].time_sec)
        cx1, cy1 = ordered[i - 1].centroid
        cx2, cy2 = ordered[i].centroid
        dx = cx2 - cx1
        dy = cy2 - cy1
        dist = math.hypot(dx, dy)
        speeds[i] = dist / dt
        if dist >= min_motion_px:
            headings[i] = math.atan2(dy, dx)

    if n >= 2:
        speeds[0] = speeds[1]

    for i in range(1, n):
        dt = max(1e-3, ordered[i].time_sec - ordered[i - 1].time_sec)
        accels[i] = (speeds[i] - speeds[i - 1]) / dt

    return _TrackKinematics(obs=ordered, speeds=speeds, accels=accels, headings=headings)


def _has_abrupt_deceleration(
    kin: _TrackKinematics,
    idx: int,
    cfg: AccidentDetectionConfig,
) -> tuple[bool, float]:
    """Check if track exhibits sudden deceleration ending around index `idx`.

    Returns (triggered, severity_ratio_0_to_1).
    """
    if idx <= 0 or idx >= len(kin.obs):
        return False, 0.0

    cur_t = kin.obs[idx].time_sec
    cur_speed = kin.speeds[idx]

    # Look back within decel_window_sec for peak prior speed
    peak_prior_speed = 0.0
    peak_idx = idx
    for j in range(idx - 1, -1, -1):
        if cur_t - kin.obs[j].time_sec > cfg.decel_window_sec:
            break
        if kin.speeds[j] > peak_prior_speed:
            peak_prior_speed = kin.speeds[j]
            peak_idx = j

    if peak_prior_speed < cfg.min_moving_speed_px_s:
        return False, 0.0

    drop_ratio = (peak_prior_speed - cur_speed) / max(peak_prior_speed, 1e-3)
    dt = max(1e-3, cur_t - kin.obs[peak_idx].time_sec)
    decel = (peak_prior_speed - cur_speed) / dt

    if (
        decel >= cfg.sudden_decel_threshold_px_s2
        and drop_ratio >= cfg.sudden_speed_drop_ratio
    ):
        severity = min(1.0, (decel / (cfg.sudden_decel_threshold_px_s2 * 2.0)) * 0.5 + drop_ratio * 0.5)
        return True, round(severity, 4)

    return False, 0.0


def _merge_candidate(
    registry: dict[tuple[str, tuple[int, ...]], dict[str, Any]],
    candidate_type: str,
    vehicle_ids: list[int],
    confidence_score: float,
    timestamp: str,
    signals: list[str],
    start_frame: int,
    peak_frame: int,
    end_frame: int,
) -> None:
    """Deduplicate and merge candidate events of the same type and vehicle set."""
    key_ids = tuple(sorted(set(vehicle_ids)))
    key = (candidate_type, key_ids)
    clamped_conf = round(min(0.95, max(0.05, confidence_score)), 4)

    existing = registry.get(key)
    if existing is None:
        registry[key] = {
            "incident_candidate_type": candidate_type,
            "involved_vehicle_ids": list(key_ids),
            "confidence_score": clamped_conf,
            "timestamp": timestamp,
            "signals_triggered": list(dict.fromkeys(signals)),
            "frame_window": {
                "start_frame": start_frame,
                "peak_frame": peak_frame,
                "end_frame": end_frame,
            },
        }
    else:
        if clamped_conf > existing["confidence_score"]:
            existing["confidence_score"] = clamped_conf
            existing["timestamp"] = timestamp
            existing["frame_window"]["peak_frame"] = peak_frame
        existing["frame_window"]["start_frame"] = min(
            existing["frame_window"]["start_frame"], start_frame
        )
        existing["frame_window"]["end_frame"] = max(
            existing["frame_window"]["end_frame"], end_frame
        )
        for sig in signals:
            if sig not in existing["signals_triggered"]:
                existing["signals_triggered"].append(sig)


def analyze_tracks_for_candidates(
    tracks: dict[int, list[TrackObservation]],
    config: AccidentDetectionConfig | None = None,
) -> list[dict[str, Any]]:
    """Pure multi-signal temporal trajectory analyzer for accident candidates.

    Normal traffic and normal gradual vehicle stops do NOT trigger candidates.
    At least two corroborating kinematic/spatial/temporal signals are required.
    """
    cfg = config or AccidentDetectionConfig()
    kinematics: dict[int, _TrackKinematics] = {
        vid: _compute_track_kinematics(obs_list)
        for vid, obs_list in tracks.items()
        if len(obs_list) >= 2
    }
    if not kinematics:
        return []

    registry: dict[tuple[str, tuple[int, ...]], dict[str, Any]] = {}

    # Track abrupt deceleration events per vehicle for cross-vehicle disruption checks
    abrupt_decel_events: list[tuple[int, int, float, tuple[float, float]]] = []
    swerve_events: list[tuple[int, int, float, tuple[float, float]]] = []

    # 1. Per-track analysis: sudden_abnormal_deceleration, suspicious_movement_pattern, stopped_or_fallen_vehicle
    for vid, kin in kinematics.items():
        obs = kin.obs
        n = len(obs)
        baseline_ar = obs[0].aspect_ratio

        # 1a. Detect swerving / erratic heading reversals
        heading_indices = [i for i, h in enumerate(kin.headings) if h is not None and kin.speeds[i] >= cfg.min_moving_speed_px_s]
        for ptr in range(len(heading_indices)):
            i0 = heading_indices[ptr]
            t0 = obs[i0].time_sec
            reversals = 0
            last_signed: float | None = None
            window_end = i0
            for ptr2 in range(ptr + 1, len(heading_indices)):
                j_prev = heading_indices[ptr2 - 1]
                j_cur = heading_indices[ptr2]
                if obs[j_cur].time_sec - t0 > cfg.swerve_window_sec:
                    break
                window_end = j_cur
                h_prev = kin.headings[j_prev]
                h_cur = kin.headings[j_cur]
                if h_prev is None or h_cur is None:
                    continue
                sdiff = _signed_angle_diff_rad(h_prev, h_cur)
                if abs(sdiff) >= cfg.swerve_angle_rad:
                    if last_signed is None or (sdiff * last_signed < 0):
                        reversals += 1
                    last_signed = sdiff

            if reversals >= cfg.min_heading_reversals:
                conf = min(0.88, 0.45 + 0.15 * reversals)
                swerve_events.append((vid, obs[window_end].frame_number, obs[window_end].time_sec, obs[window_end].centroid))
                _merge_candidate(
                    registry=registry,
                    candidate_type="suspicious_movement_pattern",
                    vehicle_ids=[vid],
                    confidence_score=conf,
                    timestamp=obs[window_end].timestamp,
                    signals=["erratic_lateral_swerve", "repeated_heading_reversals"],
                    start_frame=obs[i0].frame_number,
                    peak_frame=obs[window_end].frame_number,
                    end_frame=obs[window_end].frame_number,
                )

        # 1b. Check each frame for abrupt deceleration
        for i in range(1, n):
            is_decel, decel_sev = _has_abrupt_deceleration(kin, i, cfg)
            if not is_decel:
                continue

            abrupt_decel_events.append((vid, obs[i].frame_number, obs[i].time_sec, obs[i].centroid))

            # Look for secondary corroborating signal (never deceleration alone)
            secondary_signals: list[str] = []

            # Heading anomaly around deceleration
            prev_h = next((kin.headings[k] for k in range(i - 1, -1, -1) if kin.headings[k] is not None), None)
            cur_h = kin.headings[i]
            if prev_h is not None and cur_h is not None and _angle_diff_rad(prev_h, cur_h) >= 0.75:
                secondary_signals.append("trajectory_heading_anomaly")

            # Aspect ratio shift (e.g. tipping/rotation)
            ar_shift = abs(obs[i].aspect_ratio - baseline_ar) / max(baseline_ar, 1e-3)
            if ar_shift >= cfg.aspect_ratio_shift_threshold:
                secondary_signals.append("abnormal_aspect_ratio_shift")

            if secondary_signals:
                conf = 0.45 + 0.30 * decel_sev + 0.10 * len(secondary_signals)
                _merge_candidate(
                    registry=registry,
                    candidate_type="sudden_abnormal_deceleration",
                    vehicle_ids=[vid],
                    confidence_score=conf,
                    timestamp=obs[i].timestamp,
                    signals=["sudden_abrupt_deceleration", *secondary_signals],
                    start_frame=obs[max(0, i - 2)].frame_number,
                    peak_frame=obs[i].frame_number,
                    end_frame=obs[min(n - 1, i + 2)].frame_number,
                )

        # 1c. Sustained stationary window check (ONLY with prior abrupt decel, aspect ratio shift, or nearby swerve)
        stat_start: int | None = None
        for i in range(n):
            if kin.speeds[i] <= cfg.stop_speed_px_s:
                if stat_start is None:
                    stat_start = i
            else:
                stat_start = None

            if stat_start is not None:
                dur = obs[i].time_sec - obs[stat_start].time_sec
                count_obs = i - stat_start + 1
                if dur >= cfg.stationary_window_sec and count_obs >= cfg.min_stationary_obs:
                    context_signals: list[str] = []

                    # Check prior abrupt deceleration just before stopping
                    for k in range(max(1, stat_start - 3), min(n, stat_start + 2)):
                        ok_dec, _ = _has_abrupt_deceleration(kin, k, cfg)
                        if ok_dec:
                            context_signals.append("prior_abrupt_deceleration")
                            break

                    # Check aspect ratio shift (e.g. fallen motorcycle or tipped vehicle)
                    ar_shift = abs(obs[i].aspect_ratio - baseline_ar) / max(baseline_ar, 1e-3)
                    if ar_shift >= cfg.aspect_ratio_shift_threshold or (
                        obs[i].vehicle_class == "motorcycle" and obs[i].aspect_ratio >= 1.35 and baseline_ar < 1.15
                    ):
                        context_signals.append("abnormal_aspect_ratio_shift")

                    # Check if another vehicle swerved nearby while this vehicle was stopped
                    cx, cy = obs[i].centroid
                    for ovid, _, otime, (ox, oy) in swerve_events:
                        if ovid != vid and abs(otime - obs[i].time_sec) <= cfg.stationary_window_sec:
                            if math.hypot(ox - cx, oy - cy) <= cfg.disruption_radius_px:
                                context_signals.append("surrounding_vehicle_swerve")
                                break

                    if context_signals:
                        conf = 0.48 + 0.16 * len(context_signals)
                        _merge_candidate(
                            registry=registry,
                            candidate_type="stopped_or_fallen_vehicle",
                            vehicle_ids=[vid],
                            confidence_score=conf,
                            timestamp=obs[stat_start].timestamp,
                            signals=["sustained_stationary_window", *context_signals],
                            start_frame=obs[stat_start].frame_number,
                            peak_frame=obs[stat_start].frame_number,
                            end_frame=obs[i].frame_number,
                        )

    # 2. Cross-vehicle disruption check for abrupt deceleration (nearby traffic disruption)
    for vid, fnum, tsec, (cx, cy) in abrupt_decel_events:
        kin = kinematics[vid]
        idx = next((k for k, o in enumerate(kin.obs) if o.frame_number == fnum), None)
        if idx is None:
            continue
        disrupted = False
        for ovid, ofnum, otime, (ox, oy) in abrupt_decel_events + swerve_events:
            if ovid != vid and abs(otime - tsec) <= 1.5 and math.hypot(ox - cx, oy - cy) <= cfg.disruption_radius_px:
                disrupted = True
                break
        if disrupted:
            _merge_candidate(
                registry=registry,
                candidate_type="sudden_abnormal_deceleration",
                vehicle_ids=[vid],
                confidence_score=0.68,
                timestamp=kin.obs[idx].timestamp,
                signals=["sudden_abrupt_deceleration", "nearby_traffic_disruption"],
                start_frame=kin.obs[max(0, idx - 2)].frame_number,
                peak_frame=fnum,
                end_frame=kin.obs[min(len(kin.obs) - 1, idx + 2)].frame_number,
            )

    # 3. Pairwise collision check: close proximity / IoU + pre-contact approach + post-contact decel/stop
    vids = sorted(kinematics.keys())
    frame_lookup: dict[int, dict[int, int]] = {
        vid: {o.frame_number: idx for idx, o in enumerate(kinematics[vid].obs)}
        for vid in vids
    }

    for a_i in range(len(vids)):
        for b_i in range(a_i + 1, len(vids)):
            vid_a = vids[a_i]
            vid_b = vids[b_i]
            kin_a = kinematics[vid_a]
            kin_b = kinematics[vid_b]

            common_frames = sorted(
                set(frame_lookup[vid_a].keys()) & set(frame_lookup[vid_b].keys())
            )
            if len(common_frames) < 2:
                continue

            for fnum in common_frames:
                ia = frame_lookup[vid_a][fnum]
                ib = frame_lookup[vid_b][fnum]
                obs_a = kin_a.obs[ia]
                obs_b = kin_b.obs[ib]

                iou = compute_bbox_iou(obs_a.bbox, obs_b.bbox)
                dist = math.hypot(
                    obs_a.centroid[0] - obs_b.centroid[0],
                    obs_a.centroid[1] - obs_b.centroid[1],
                )
                avg_diag = max(1.0, 0.5 * (obs_a.diagonal + obs_b.diagonal))
                norm_dist = dist / avg_diag

                has_overlap = iou >= cfg.collision_iou_threshold
                has_proximity = norm_dist <= cfg.collision_proximity_norm
                if not (has_overlap or has_proximity):
                    continue

                # Signal 2: Pre-contact approach (distance decreasing & at least one moving)
                approached = False
                if ia > 0 and ib > 0:
                    prev_a = kin_a.obs[ia - 1]
                    prev_b = kin_b.obs[ib - 1]
                    prev_dist = math.hypot(
                        prev_a.centroid[0] - prev_b.centroid[0],
                        prev_a.centroid[1] - prev_b.centroid[1],
                    )
                    max_prior_speed = max(kin_a.speeds[ia - 1], kin_b.speeds[ib - 1])
                    if prev_dist > dist + 1.0 and max_prior_speed >= cfg.min_moving_speed_px_s:
                        approached = True

                if not approached:
                    continue

                # Signal 3: Post-contact sudden deceleration or stop in either vehicle
                post_decel = False
                for kin_x, ix in ((kin_a, ia), (kin_b, ib)):
                    for k in range(ix, min(len(kin_x.obs), ix + 4)):
                        ok_dec, _ = _has_abrupt_deceleration(kin_x, k, cfg)
                        if ok_dec:
                            post_decel = True
                            break
                    if post_decel:
                        break

                if not post_decel:
                    continue

                signals = [
                    "bbox_overlap_iou" if has_overlap else "close_vehicle_proximity",
                    "pre_contact_approach",
                    "post_contact_sudden_deceleration",
                ]
                conf = 0.72 + (0.12 if has_overlap else 0.05) + min(0.10, iou * 0.5)
                _merge_candidate(
                    registry=registry,
                    candidate_type="possible_collision",
                    vehicle_ids=[vid_a, vid_b],
                    confidence_score=conf,
                    timestamp=obs_a.timestamp,
                    signals=signals,
                    start_frame=kin_a.obs[max(0, ia - 2)].frame_number,
                    peak_frame=fnum,
                    end_frame=kin_a.obs[min(len(kin_a.obs) - 1, ia + 3)].frame_number,
                )

    results: list[dict[str, Any]] = []
    for item in registry.values():
        inc_id = f"inc-{uuid.uuid4().hex[:12]}"
        results.append(
            {
                "incident_id": inc_id,
                "incident_candidate_type": item["incident_candidate_type"],
                "confidence_score": item["confidence_score"],
                "timestamp": item["timestamp"],
                "signals_triggered": item["signals_triggered"],
                "involved_vehicle_ids": item["involved_vehicle_ids"],
                "frame_window": item["frame_window"],
                "verification_status": "PENDING",
                "limitations": list(BASELINE_LIMITATIONS),
            }
        )

    results.sort(key=lambda r: r["frame_window"]["peak_frame"])
    return results


def _draw_accident_frame(
    frame: np.ndarray,
    frame_dets: list[TrackObservation],
    frame_number: int,
) -> np.ndarray:
    """Draw tracked vehicle bounding boxes and IDs on a video frame."""
    annotated = frame.copy()
    for obs in frame_dets:
        x1, y1, x2, y2 = [int(round(v)) for v in obs.bbox]
        cv2.rectangle(annotated, (x1, y1), (x2, y2), (56, 189, 248), 2)
        label = f"#{obs.vehicle_id} {obs.vehicle_class} {obs.confidence:.2f}"
        cv2.putText(
            annotated,
            label,
            (x1, max(16, y1 - 6)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (56, 189, 248),
            1,
            cv2.LINE_AA,
        )
    cv2.putText(
        annotated,
        f"Accident Analysis | Frame {frame_number}",
        (12, 26),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (248, 250, 252),
        2,
        cv2.LINE_AA,
    )
    return annotated


def _extract_evidence_clip(
    annotated_master_path: Path,
    clip_path: Path,
    start_frame: int,
    end_frame: int,
    padding_frames: int,
    fps: float,
    width: int,
    height: int,
    candidate_label: str,
) -> None:
    """Slice an annotated MP4 evidence clip around the candidate event window."""
    cap = cv2.VideoCapture(str(annotated_master_path))
    if not cap.isOpened():
        raise VideoProcessingError(
            f"Unable to read annotated video for evidence slicing: {annotated_master_path}"
        )

    writer: cv2.VideoWriter | None = None
    try:
        writer = _open_video_writer(clip_path, fps, width, height)
        lo = max(1, start_frame - padding_frames)
        hi = max(lo, end_frame + padding_frames)
        frame_idx = 0
        written = 0
        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                break
            frame_idx += 1
            if lo <= frame_idx <= hi:
                cv2.putText(
                    frame,
                    f"CANDIDATE: {candidate_label} [PENDING VERIFICATION]",
                    (12, height - 16),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (0, 165, 255),
                    2,
                    cv2.LINE_AA,
                )
                writer.write(frame)
                written += 1
            if frame_idx > hi:
                break

        if written == 0:
            # Fallback: write at least the first frame if window was outside processed frames
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, frame = cap.read()
            if ok and frame is not None:
                writer.write(frame)
    finally:
        cap.release()
        if writer is not None:
            writer.release()


class AccidentDetectionService:
    """YOLOv8 + ByteTrack + temporal multi-signal road accident candidate detector."""

    def __init__(self, model_factory: Callable[[str], Any] | None = None) -> None:
        if model_factory is not None:
            self._model_factory = model_factory
        else:
            def _lazy_factory(path):
                from ultralytics import YOLO

                return YOLO(path)

            self._model_factory = _lazy_factory

    def analyze_video(
        self,
        video_path: str | Path,
        camera_id: str,
        output_dir: str | Path,
        config: AccidentDetectionConfig | None = None,
        start_timestamp: datetime | None = None,
    ) -> dict[str, Any]:
        """Analyze a road video for accident candidates and save MP4 evidence clips.

        Returns:
            Dictionary with keys:
              - `camera_id`, `total_frames`, `processed_frames`, `fps`,
                `device_requested`, `device_used`, `gpu_fallback_warning`,
                `candidates_detected`, `candidates`, `verification_required`,
                `limitations_summary`.
        """
        if not ML_AVAILABLE:
            raise VideoDetectionError(
                "Accident detection ML dependencies are not installed on this "
                "deployment (light Render build). Use full requirements.txt on "
                "a larger instance; API otherwise runs in demo mode.",
                status_code=503, error_code="ML_NOT_AVAILABLE")
        cfg = config or AccidentDetectionConfig()
        src_path = Path(video_path)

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
        out_dir.mkdir(parents=True, exist_ok=True)
        master_path = out_dir / f"_master_{camera_id}_{uuid.uuid4().hex[:8]}.mp4"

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

        tracks: dict[int, list[TrackObservation]] = {}
        writer: cv2.VideoWriter | None = None
        total_frames = 0
        processed_frames = 0

        try:
            writer = _open_video_writer(master_path, fps, width, height)
            while True:
                ok, frame = cap.read()
                if not ok or frame is None:
                    break

                total_frames += 1
                if (total_frames - 1) % cfg.frame_stride != 0:
                    continue

                processed_frames += 1
                time_sec = (total_frames - 1) / fps
                frame_ts = (base_ts + timedelta(seconds=time_sec)).isoformat()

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

                frame_obs: list[TrackObservation] = []
                if results and results[0].boxes is not None and len(results[0].boxes) > 0:
                    boxes = results[0].boxes
                    xyxy_list = boxes.xyxy.cpu().tolist()
                    cls_list = boxes.cls.cpu().tolist()
                    conf_list = boxes.conf.cpu().tolist()
                    id_list = (
                        boxes.id.cpu().tolist()
                        if boxes.id is not None
                        else [-1] * len(xyxy_list)
                    )
                    for xyxy, cls_id, conf_val, tid_val in zip(
                        xyxy_list, cls_list, conf_list, id_list
                    ):
                        vehicle_class = VEHICLE_CLASS_MAP.get(int(cls_id))
                        tid = int(tid_val) if tid_val is not None else -1
                        if vehicle_class is None or tid < 0:
                            continue
                        obs = TrackObservation(
                            frame_number=processed_frames,
                            time_sec=time_sec,
                            timestamp=frame_ts,
                            vehicle_id=tid,
                            vehicle_class=vehicle_class,
                            confidence=round(float(conf_val), 4),
                            bbox=tuple(round(float(v), 2) for v in xyxy),  # type: ignore[arg-type]
                        )
                        frame_obs.append(obs)
                        tracks.setdefault(tid, []).append(obs)

                annotated = _draw_accident_frame(frame, frame_obs, total_frames)
                writer.write(annotated)

        except VideoDetectionError:
            raise
        except Exception as exc:
            raise VideoProcessingError(
                f"Error analyzing video '{src_path.name}' for accident candidates: {exc}"
            ) from exc
        finally:
            cap.release()
            if writer is not None:
                writer.release()

        if total_frames == 0:
            master_path.unlink(missing_ok=True)
            raise InvalidVideoError(
                f"Video file contains 0 readable frames: {src_path.name}"
            )

        candidates = analyze_tracks_for_candidates(tracks, cfg)
        padding_frames = max(1, int(round(cfg.evidence_padding_sec * (fps / cfg.frame_stride))))
        effective_fps = max(1.0, fps / cfg.frame_stride)

        for cand in candidates:
            inc_id = cand["incident_id"]
            clip_filename = f"evidence_{inc_id}.mp4"
            clip_path = out_dir / clip_filename
            fw = cand["frame_window"]
            _extract_evidence_clip(
                annotated_master_path=master_path,
                clip_path=clip_path,
                start_frame=fw["start_frame"],
                end_frame=fw["end_frame"],
                padding_frames=padding_frames,
                fps=effective_fps,
                width=width,
                height=height,
                candidate_label=cand["incident_candidate_type"],
            )
            cand["camera_id"] = camera_id
            cand["evidence_reference"] = clip_filename
            cand["evidence_path"] = str(clip_path)

        master_path.unlink(missing_ok=True)

        logger.info(
            "Accident candidate analysis complete for %s (%s): frames=%d, candidates=%d",
            src_path.name,
            camera_id,
            total_frames,
            len(candidates),
        )

        return {
            "camera_id": camera_id,
            "total_frames": total_frames,
            "processed_frames": processed_frames,
            "fps": round(fps, 2),
            "device_requested": device_requested,
            "device_used": device_used,
            "gpu_fallback_warning": gpu_warning,
            "candidates_detected": len(candidates),
            "candidates": candidates,
            "verification_required": True,
            "limitations_summary": LIMITATIONS_SUMMARY,
        }


accident_detection_service = AccidentDetectionService()
