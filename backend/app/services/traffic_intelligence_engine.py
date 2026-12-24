"""Pluggable Traffic Intelligence and Congestion Prediction Engine.

Provides:
- ``BaseCongestionPredictor``: Abstract interface so predictors can be swapped
  without changing API or service callers when real Odisha traffic datasets
  become available.
- ``RuleBasedBaselinePredictor``: Transparent Pandas/NumPy heuristic baseline
  marked as ``DEMO`` with ``model_confidence=None`` (never fabricates
  confidence for uncalibrated or rule-based outputs).
- ``SklearnCongestionPredictor`` & optional ``XGBoostCongestionPredictor``:
  Replaceable ML predictors that only run when explicitly fitted on real
  labeled data and only emit ``model_confidence`` when genuinely calibrated.
- ``extract_metrics_from_video_summary``: Converts a MongoDB
  ``video_detection_summaries`` document into vehicle count, category
  distribution, and road occupancy metrics.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Mapping, Optional, Sequence

try:  # Optional ML deps: light deploys use the pure-Python rule-based baseline.
    import numpy as np
    import pandas as pd
    from sklearn.calibration import CalibratedClassifierCV
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.linear_model import LogisticRegression

    ML_AVAILABLE = True
except ImportError:  # pragma: no cover - light deploys
    np = None  # type: ignore[assignment]
    pd = None  # type: ignore[assignment]
    CalibratedClassifierCV = None  # type: ignore[assignment,misc]
    RandomForestClassifier = None  # type: ignore[assignment,misc]
    LogisticRegression = None  # type: ignore[assignment,misc]
    ML_AVAILABLE = False

    class _NumpyShim:  # Minimal pure-Python stand-in for the rule-based baseline.
        ndarray = list  # type: ignore[assignment]

        @staticmethod
        def clip(value, low, high):
            return max(low, min(high, value))

        @staticmethod
        def isnan(value):
            return value != value  # noqa: PLR0124 - NaN check without math import dance

        @staticmethod
        def mean(values):
            vals = list(values)
            return sum(vals) / len(vals) if vals else 0.0

        @staticmethod
        def array(values, dtype=None):
            return [dtype(v) if dtype else v for v in values]

        @staticmethod
        def asarray(values, dtype=None):
            return _NumpyShim.array(list(values), dtype=dtype)

        @staticmethod
        def max(values):
            return max(values)

        @staticmethod
        def unique(values, return_counts=False):
            uniq = sorted(set(values))
            if return_counts:
                return uniq, [list(values).count(u) for u in uniq]
            return uniq

    np = _NumpyShim()  # type: ignore[assignment]

try:
    import xgboost as xgb  # type: ignore[import-untyped]

    XGBOOST_AVAILABLE = True
except ImportError:
    xgb = None  # type: ignore[assignment]
    XGBOOST_AVAILABLE = False

from app.models.domain import DEMO_TAG


class IntelligenceCongestionLevel(str, Enum):
    """Uppercase congestion classification for the intelligence engine."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


CONGESTION_LABELS: tuple[str, ...] = (
    IntelligenceCongestionLevel.LOW.value,
    IntelligenceCongestionLevel.MEDIUM.value,
    IntelligenceCongestionLevel.HIGH.value,
)

# Passenger Car Unit (PCU) inspired weights for Indian/Odisha mixed traffic
CATEGORY_PCU_WEIGHTS: dict[str, float] = {
    "motorcycle": 0.5,
    "car": 1.0,
    "bus": 2.5,
    "truck": 3.0,
}

DEFAULT_CATEGORIES: tuple[str, ...] = ("car", "motorcycle", "bus", "truck")

FEATURE_NAMES: tuple[str, ...] = (
    "vehicle_count",
    "weighted_load",
    "road_occupancy_ratio",
    "car_count",
    "motorcycle_count",
    "bus_count",
    "truck_count",
    "heavy_vehicle_ratio",
    "hist_mean_count",
    "hist_trend_delta",
    "hour_of_day",
    "day_of_week",
    "is_weekend",
    "is_peak_hour",
    "horizon_minutes",
)

_DAY_NAME_MAP: dict[str, int] = {
    "mon": 0,
    "monday": 0,
    "tue": 1,
    "tuesday": 1,
    "wed": 2,
    "wednesday": 2,
    "thu": 3,
    "thursday": 3,
    "fri": 4,
    "friday": 4,
    "sat": 5,
    "saturday": 5,
    "sun": 6,
    "sunday": 6,
}


class ModelNotFittedError(RuntimeError):
    """Raised when an ML predictor is invoked before being fitted on real data."""


@dataclass
class VehicleCategoryDistribution:
    """Vehicle counts broken down by road category."""

    car: int = 0
    motorcycle: int = 0
    bus: int = 0
    truck: int = 0

    def total(self) -> int:
        return max(0, int(self.car)) + max(0, int(self.motorcycle)) + max(0, int(self.bus)) + max(0, int(self.truck))

    def to_dict(self) -> dict[str, int]:
        return {
            "car": max(0, int(self.car)),
            "motorcycle": max(0, int(self.motorcycle)),
            "bus": max(0, int(self.bus)),
            "truck": max(0, int(self.truck)),
        }

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any] | "VehicleCategoryDistribution" | None) -> "VehicleCategoryDistribution":
        if data is None:
            return cls()
        if isinstance(data, VehicleCategoryDistribution):
            return cls(
                car=max(0, int(data.car)),
                motorcycle=max(0, int(data.motorcycle)),
                bus=max(0, int(data.bus)),
                truck=max(0, int(data.truck)),
            )
        return cls(
            car=max(0, int(data.get("car", 0) or 0)),
            motorcycle=max(0, int(data.get("motorcycle", 0) or 0)),
            bus=max(0, int(data.get("bus", 0) or 0)),
            truck=max(0, int(data.get("truck", 0) or 0)),
        )


@dataclass
class HistoricalObservation:
    """Single historical traffic observation for trend analysis."""

    vehicle_count: int = 0
    road_occupancy: float = 0.0
    timestamp: Optional[datetime] = None
    congestion_level: Optional[str] = None
    average_speed_kmh: Optional[float] = None


@dataclass
class TrafficFeatureInput:
    """Normalized input payload for congestion classification and prediction."""

    junction_id: str
    junction_name: Optional[str] = None
    vehicle_count: int = 0
    vehicle_category_distribution: dict[str, int] | VehicleCategoryDistribution = field(
        default_factory=VehicleCategoryDistribution
    )
    road_occupancy: float = 0.0
    historical_observations: Sequence[Mapping[str, Any] | HistoricalObservation] = field(
        default_factory=list
    )
    time_of_day: Optional[int | float | str] = None
    day_of_week: Optional[int | str] = None
    horizon_minutes: int = 30
    average_speed_kmh: Optional[float] = None


@dataclass
class VideoSummaryMetrics:
    """Traffic metrics extracted from a video_detection_summaries document."""

    vehicle_count: int
    vehicle_category_distribution: dict[str, int]
    road_occupancy: float
    max_road_occupancy: float = 0.0
    camera_id: Optional[str] = None
    summary_id: Optional[str] = None
    total_frames: int = 0
    duration_seconds: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class CongestionPredictionResult:
    """Standardized output returned by all congestion predictors."""

    junction_id: str
    junction_name: str
    current_congestion_level: str
    predicted_congestion_level: str
    prediction_horizon: str
    horizon_minutes: int
    model_confidence: Optional[float]
    is_demo: bool
    demo_tag: Optional[str]
    model_type: str
    is_calibrated: bool
    analysis: dict[str, Any]
    timestamp: datetime

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def normalize_road_occupancy(value: float | int | None) -> float:
    """Normalize road occupancy from either [0..1] ratio or [0..100] percent to [0.0, 1.0].

    Values <= 1.0 are treated as ratios; values > 1.0 are treated as percentages.
    """
    if value is None:
        return 0.0
    numeric = float(value)
    if np.isnan(numeric) or numeric <= 0.0:
        return 0.0
    ratio = numeric if numeric <= 1.0 else numeric / 100.0
    return round(float(np.clip(ratio, 0.0, 1.0)), 4)


def parse_hour_of_day(time_of_day: Optional[int | float | str], reference_dt: Optional[datetime] = None) -> float:
    """Parse hour of day in [0.0, 24.0) from int, float, 'HH:MM', or fallback to reference_dt."""
    if time_of_day is None:
        dt = reference_dt or datetime.now(timezone.utc)
        return float(dt.hour) + float(dt.minute) / 60.0

    if isinstance(time_of_day, (int, float)):
        return float(np.clip(float(time_of_day), 0.0, 23.99))

    text = str(time_of_day).strip()
    if ":" in text:
        parts = text.split(":")
        try:
            hour = int(parts[0])
            minute = int(parts[1]) if len(parts) > 1 else 0
            return float(np.clip(hour + minute / 60.0, 0.0, 23.99))
        except ValueError:
            pass

    try:
        return float(np.clip(float(text), 0.0, 23.99))
    except ValueError:
        dt = reference_dt or datetime.now(timezone.utc)
        return float(dt.hour) + float(dt.minute) / 60.0


def parse_day_of_week(day_of_week: Optional[int | str], reference_dt: Optional[datetime] = None) -> int:
    """Parse day of week as 0 (Monday) through 6 (Sunday)."""
    if day_of_week is None:
        dt = reference_dt or datetime.now(timezone.utc)
        return int(dt.weekday())

    if isinstance(day_of_week, int):
        return int(np.clip(day_of_week, 0, 6))

    text = str(day_of_week).strip().lower()
    if text in _DAY_NAME_MAP:
        return _DAY_NAME_MAP[text]

    try:
        return int(np.clip(int(text), 0, 6))
    except ValueError:
        dt = reference_dt or datetime.now(timezone.utc)
        return int(dt.weekday())


def is_peak_hour_window(hour: float, day_idx: int) -> tuple[bool, str]:
    """Return whether (hour, day_idx) falls in a typical Odisha urban peak window."""
    is_weekend = day_idx >= 5
    if 8.0 <= hour < 11.0:
        return (not is_weekend), ("weekend_morning" if is_weekend else "morning_peak")
    if 17.0 <= hour < 21.0:
        return True, ("weekend_evening_peak" if is_weekend else "evening_peak")
    if hour >= 23.0 or hour < 5.5:
        return False, "late_night_off_peak"
    return False, "midday_normal"


def compute_weighted_load(
    vehicle_count: int,
    distribution: VehicleCategoryDistribution,
) -> tuple[float, float]:
    """Compute PCU-weighted vehicle load and heavy-vehicle ratio."""
    dist_dict = distribution.to_dict()
    weighted_sum = sum(
        dist_dict[cat] * CATEGORY_PCU_WEIGHTS[cat]
        for cat in DEFAULT_CATEGORIES
    )
    dist_total = distribution.total()
    effective_count = max(int(vehicle_count), dist_total)
    if effective_count > dist_total:
        # Uncategorized vehicles default to 1.0 PCU (passenger car equivalent)
        weighted_sum += float(effective_count - dist_total)

    heavy_count = dist_dict["bus"] + dist_dict["truck"]
    heavy_ratio = (heavy_count / effective_count) if effective_count > 0 else 0.0
    return round(float(weighted_sum), 3), round(float(heavy_ratio), 4)


def analyze_historical_observations(
    observations: Sequence[Mapping[str, Any] | HistoricalObservation],
) -> dict[str, Any]:
    """Analyze historical traffic observations using Pandas and NumPy."""
    if not observations:
        return {
            "count": 0,
            "mean_vehicle_count": None,
            "moving_avg_vehicle_count": None,
            "mean_occupancy_ratio": None,
            "volume_delta": 0.0,
            "occupancy_delta": 0.0,
            "trend_direction": "insufficient_data",
        }

    rows: list[dict[str, Any]] = []
    for idx, obs in enumerate(observations):
        if isinstance(obs, HistoricalObservation):
            rows.append(
                {
                    "order": idx,
                    "timestamp": obs.timestamp,
                    "vehicle_count": max(0, int(obs.vehicle_count)),
                    "occupancy_ratio": normalize_road_occupancy(obs.road_occupancy),
                }
            )
        else:
            raw_occ = obs.get("road_occupancy", obs.get("occupancy_percent", 0.0))
            rows.append(
                {
                    "order": idx,
                    "timestamp": obs.get("timestamp") or obs.get("recorded_at"),
                    "vehicle_count": max(0, int(obs.get("vehicle_count", 0) or 0)),
                    "occupancy_ratio": normalize_road_occupancy(raw_occ),
                }
            )

    # Pure-Python sort/aggregate (no pandas needed on light deploys).
    def _ts_key(row):
        ts = row.get("timestamp")
        return (0, str(ts)) if ts else (1, "")

    rows = sorted(rows, key=lambda r: (_ts_key(r), r["order"]))
    counts = [float(r["vehicle_count"]) for r in rows]
    occupancies = [float(r["occupancy_ratio"]) for r in rows]

    mean_count = float(np.mean(counts))
    mean_occ = float(np.mean(occupancies))

    window = min(3, len(rows))
    moving_avg = float(np.mean(counts[-window:])) if window else 0.0

    if len(counts) >= 2:
        # Compare latest observation against earlier observations
        volume_delta = float(counts[-1] - np.mean(counts[:-1]))
        occ_delta = float(occupancies[-1] - np.mean(occupancies[:-1]))
    else:
        volume_delta = 0.0
        occ_delta = 0.0

    if volume_delta >= 5.0 or occ_delta >= 0.05:
        trend_direction = "rising"
    elif volume_delta <= -5.0 or occ_delta <= -0.05:
        trend_direction = "falling"
    else:
        trend_direction = "stable"

    return {
        "count": int(len(rows)),
        "mean_vehicle_count": round(mean_count, 2),
        "moving_avg_vehicle_count": round(moving_avg, 2),
        "mean_occupancy_ratio": round(mean_occ, 4),
        "volume_delta": round(volume_delta, 2),
        "occupancy_delta": round(occ_delta, 4),
        "trend_direction": trend_direction,
    }


def extract_feature_vector(
    traffic_input: TrafficFeatureInput,
    reference_dt: Optional[datetime] = None,
) -> tuple[np.ndarray, dict[str, Any]]:
    """Build deterministic NumPy feature vector and structured context for predictors."""
    now = reference_dt or datetime.now(timezone.utc)
    dist = VehicleCategoryDistribution.from_mapping(traffic_input.vehicle_category_distribution)
    dist_dict = dist.to_dict()
    effective_count = max(0, int(traffic_input.vehicle_count), dist.total())
    weighted_load, heavy_ratio = compute_weighted_load(effective_count, dist)
    occ_ratio = normalize_road_occupancy(traffic_input.road_occupancy)

    history = analyze_historical_observations(traffic_input.historical_observations)
    hist_mean = float(history["mean_vehicle_count"]) if history["mean_vehicle_count"] is not None else float(effective_count)
    hist_delta = float(effective_count - hist_mean) if history["count"] > 0 else float(history["volume_delta"])

    hour = parse_hour_of_day(traffic_input.time_of_day, reference_dt=now)
    day_idx = parse_day_of_week(traffic_input.day_of_week, reference_dt=now)
    is_weekend = 1.0 if day_idx >= 5 else 0.0
    is_peak, time_window = is_peak_hour_window(hour, day_idx)
    horizon_min = max(1, int(traffic_input.horizon_minutes))

    vector = np.array(
        [
            float(effective_count),
            float(weighted_load),
            float(occ_ratio),
            float(dist_dict["car"]),
            float(dist_dict["motorcycle"]),
            float(dist_dict["bus"]),
            float(dist_dict["truck"]),
            float(heavy_ratio),
            float(hist_mean),
            float(hist_delta),
            float(hour),
            float(day_idx),
            float(is_weekend),
            1.0 if is_peak else 0.0,
            float(horizon_min),
        ],
        dtype=float,
    )

    context: dict[str, Any] = {
        "effective_vehicle_count": effective_count,
        "weighted_load": weighted_load,
        "heavy_vehicle_ratio": heavy_ratio,
        "category_distribution": dist_dict,
        "road_occupancy_ratio": occ_ratio,
        "road_occupancy_percent": round(occ_ratio * 100.0, 2),
        "history": history,
        "hour_of_day": round(hour, 2),
        "day_of_week": day_idx,
        "is_weekend": bool(is_weekend),
        "is_peak_hour": is_peak,
        "time_window": time_window,
        "horizon_minutes": horizon_min,
        "average_speed_kmh": traffic_input.average_speed_kmh,
    }
    return vector, context


def extract_metrics_from_video_summary(summary_doc: Mapping[str, Any]) -> VideoSummaryMetrics:
    """Convert a ``video_detection_summaries`` record into traffic engine inputs."""
    raw_counts = summary_doc.get("unique_counts_by_class") or {}
    dist = VehicleCategoryDistribution.from_mapping(raw_counts)

    per_frame = summary_doc.get("per_frame_counts") or []
    if summary_doc.get("unique_vehicle_count") is not None:
        vehicle_count = max(0, int(summary_doc["unique_vehicle_count"]))
    elif dist.total() > 0:
        vehicle_count = dist.total()
    elif per_frame:
        vehicle_count = int(round(float(np.mean([f.get("vehicle_count", 0) for f in per_frame]))))
    else:
        vehicle_count = max(0, int(summary_doc.get("total_detections", 0) or 0))

    raw_avg_occ = summary_doc.get("avg_road_occupancy")
    if raw_avg_occ is None and per_frame:
        raw_avg_occ = float(np.mean([f.get("road_occupancy", 0.0) for f in per_frame]))
    if raw_avg_occ is None:
        raw_avg_occ = summary_doc.get("max_road_occupancy", 0.0)

    avg_occ_ratio = normalize_road_occupancy(raw_avg_occ)
    max_occ_ratio = normalize_road_occupancy(summary_doc.get("max_road_occupancy", avg_occ_ratio))

    return VideoSummaryMetrics(
        vehicle_count=vehicle_count,
        vehicle_category_distribution=dist.to_dict(),
        road_occupancy=avg_occ_ratio,
        max_road_occupancy=max_occ_ratio,
        camera_id=summary_doc.get("camera_id"),
        summary_id=summary_doc.get("summary_id") or (str(summary_doc["_id"]) if "_id" in summary_doc else None),
        total_frames=int(summary_doc.get("total_frames", 0) or 0),
        duration_seconds=float(summary_doc.get("duration_seconds", 0.0) or 0.0),
    )


class BaseCongestionPredictor(ABC):
    """Abstract base class for pluggable congestion predictors."""

    @property
    @abstractmethod
    def model_type(self) -> str:
        """Identifier of the predictor implementation."""

    @property
    @abstractmethod
    def is_demo(self) -> bool:
        """Whether this predictor operates in demo/baseline mode."""

    @property
    @abstractmethod
    def is_calibrated(self) -> bool:
        """Whether probability outputs are genuinely calibrated."""

    @abstractmethod
    def predict(self, traffic_input: TrafficFeatureInput) -> CongestionPredictionResult:
        """Classify current congestion and predict short-term congestion."""


class RuleBasedBaselinePredictor(BaseCongestionPredictor):
    """Transparent rule-based baseline predictor using Pandas & NumPy.

    Used whenever no real trained model/historical Odisha dataset is available.
    Always marks predictions as DEMO and sets ``model_confidence=None``.
    """

    @property
    def model_type(self) -> str:
        return "rule_based_baseline"

    @property
    def is_demo(self) -> bool:
        return True

    @property
    def is_calibrated(self) -> bool:
        return False

    @staticmethod
    def _score_to_level(score: float) -> str:
        if score >= 0.65:
            return IntelligenceCongestionLevel.HIGH.value
        if score >= 0.35:
            return IntelligenceCongestionLevel.MEDIUM.value
        return IntelligenceCongestionLevel.LOW.value

    def predict(self, traffic_input: TrafficFeatureInput) -> CongestionPredictionResult:
        now = datetime.now(timezone.utc)
        _, ctx = extract_feature_vector(traffic_input, reference_dt=now)

        weighted_load: float = ctx["weighted_load"]
        occ_ratio: float = ctx["road_occupancy_ratio"]
        history: dict[str, Any] = ctx["history"]
        time_window: str = ctx["time_window"]
        horizon_min: int = ctx["horizon_minutes"]
        avg_speed: Optional[float] = ctx["average_speed_kmh"]

        # Normalized load score: 100 PCU ~ saturated urban junction
        load_score = float(np.clip(weighted_load / 100.0, 0.0, 1.0))
        occ_score = float(np.clip(occ_ratio / 0.75, 0.0, 1.0))

        # Blend weighted vehicle load and road occupancy
        current_score = 0.55 * load_score + 0.45 * occ_score

        # Incorporate speed telemetry if explicitly provided
        if avg_speed is not None:
            speed_pressure = float(np.clip((60.0 - avg_speed) / 45.0, 0.0, 1.0))
            current_score = 0.70 * current_score + 0.30 * speed_pressure

        # Direct threshold overrides for unambiguous extreme congestion
        if occ_ratio >= 0.70 or weighted_load >= 110.0 or (avg_speed is not None and avg_speed < 18.0):
            current_score = max(current_score, 0.72)
        elif occ_ratio >= 0.40 or weighted_load >= 45.0:
            current_score = max(current_score, 0.40)

        current_score = round(float(np.clip(current_score, 0.0, 1.0)), 4)
        current_level = self._score_to_level(current_score)

        # Short-term forecast: combine current state with historical trend & peak-hour adjustment
        trend_adj = 0.0
        if history["count"] > 0:
            vol_delta = float(history["volume_delta"])
            occ_delta = float(history["occupancy_delta"])
            trend_adj = float(np.clip((vol_delta / 80.0) * 0.18 + occ_delta * 0.35, -0.18, 0.18))

        peak_adj_map = {
            "morning_peak": 0.08,
            "evening_peak": 0.10,
            "weekend_evening_peak": 0.06,
            "weekend_morning": 0.02,
            "midday_normal": 0.0,
            "late_night_off_peak": -0.10,
        }
        peak_adj = peak_adj_map.get(time_window, 0.0)
        horizon_scale = float(np.clip(horizon_min / 30.0, 0.5, 1.5))

        predicted_score = round(
            float(np.clip(current_score + (trend_adj + peak_adj) * horizon_scale, 0.0, 1.0)),
            4,
        )
        predicted_level = self._score_to_level(predicted_score)

        factors: list[str] = [
            f"weighted_pcu_load={weighted_load}",
            f"road_occupancy={ctx['road_occupancy_percent']}%",
            f"time_window={time_window}",
        ]
        if history["count"] > 0:
            factors.append(
                f"history_trend={history['trend_direction']} (n={history['count']}, ma={history['moving_avg_vehicle_count']})"
            )
        else:
            factors.append("history_trend=none")

        junction_name = traffic_input.junction_name or traffic_input.junction_id
        analysis = {
            **ctx,
            "current_congestion_score": current_score,
            "predicted_congestion_score": predicted_score,
            "factors": factors,
        }

        return CongestionPredictionResult(
            junction_id=traffic_input.junction_id,
            junction_name=junction_name,
            current_congestion_level=current_level,
            predicted_congestion_level=predicted_level,
            prediction_horizon=f"{horizon_min}m",
            horizon_minutes=horizon_min,
            model_confidence=None,  # Rule-based baseline is not calibrated; never invent confidence
            is_demo=self.is_demo,
            demo_tag=DEMO_TAG,
            model_type=self.model_type,
            is_calibrated=self.is_calibrated,
            analysis=analysis,
            timestamp=now,
        )


class SklearnCongestionPredictor(BaseCongestionPredictor):
    """Replaceable scikit-learn predictor for real labeled Odisha traffic data.

    Never trains on synthetic data. Must be explicitly fitted via ``fit(X, y)``
    before calling ``predict()``. Emits ``model_confidence`` ONLY when fitted
    with ``calibrate=True`` (using ``CalibratedClassifierCV``).
    """

    def __init__(
        self,
        estimator_type: str = "random_forest",
        calibrate: bool = True,
        is_demo: bool = False,
        random_state: int = 42,
    ) -> None:
        self._estimator_type = estimator_type
        self._calibrate_requested = calibrate
        self._is_demo = is_demo
        self._random_state = random_state
        self._model: Any = None
        self._is_fitted = False
        self._is_calibrated = False
        self._classes: list[str] = []

    @property
    def model_type(self) -> str:
        suffix = "calibrated" if self._is_calibrated else "uncalibrated"
        return f"sklearn_{self._estimator_type}_{suffix}"

    @property
    def is_demo(self) -> bool:
        return self._is_demo

    @property
    def is_calibrated(self) -> bool:
        return self._is_calibrated

    def _build_base_estimator(self) -> Any:
        if self._estimator_type == "logistic_regression":
            return LogisticRegression(max_iter=1000, random_state=self._random_state)
        if self._estimator_type == "random_forest":
            return RandomForestClassifier(n_estimators=100, random_state=self._random_state)
        raise ValueError(f"Unsupported estimator_type: {self._estimator_type}")

    def fit(self, X, y: Sequence[str]) -> "SklearnCongestionPredictor":
        if not ML_AVAILABLE:
            raise ModelNotFittedError(
                "scikit-learn is not installed on this deployment (light Render "
                "build); use the rule-based baseline or full requirements.txt."
            )
        """Fit the predictor on real labeled traffic observations."""
        X_arr = np.asarray(X, dtype=float)
        y_arr = np.asarray([str(label).upper() for label in y])

        if len(X_arr) == 0 or len(X_arr) != len(y_arr):
            raise ValueError("X and y must be non-empty and have matching lengths.")

        base = self._build_base_estimator()
        if self._calibrate_requested:
            # Determine safe CV folds from smallest class count
            _, counts = np.unique(y_arr, return_counts=True)
            min_class_count = int(counts.min())
            if min_class_count < 2:
                raise ValueError(
                    "Calibrated fitting requires at least 2 samples per class; "
                    "pass calibrate=False for uncalibrated fitting."
                )
            cv_folds = min(3, min_class_count)
            self._model = CalibratedClassifierCV(estimator=base, cv=cv_folds, method="sigmoid")
            self._model.fit(X_arr, y_arr)
            self._is_calibrated = True
        else:
            self._model = base
            self._model.fit(X_arr, y_arr)
            self._is_calibrated = False

        self._classes = [str(c) for c in self._model.classes_]
        self._is_fitted = True
        return self

    def predict(self, traffic_input: TrafficFeatureInput) -> CongestionPredictionResult:
        if not self._is_fitted or self._model is None:
            raise ModelNotFittedError(
                "SklearnCongestionPredictor must be fitted on real labeled data before calling predict()."
            )

        now = datetime.now(timezone.utc)
        vector, ctx = extract_feature_vector(traffic_input, reference_dt=now)
        X_row = vector.reshape(1, -1)

        pred_label = str(self._model.predict(X_row)[0]).upper()
        confidence: Optional[float] = None
        if self._is_calibrated and hasattr(self._model, "predict_proba"):
            probs = self._model.predict_proba(X_row)[0]
            confidence = round(float(np.max(probs)), 4)

        # Current level derived transparently from current occupancy/load context
        baseline_current = RuleBasedBaselinePredictor._score_to_level(
            float(np.clip(0.55 * (ctx["weighted_load"] / 100.0) + 0.45 * (ctx["road_occupancy_ratio"] / 0.75), 0.0, 1.0))
        )

        horizon_min = ctx["horizon_minutes"]
        junction_name = traffic_input.junction_name or traffic_input.junction_id

        return CongestionPredictionResult(
            junction_id=traffic_input.junction_id,
            junction_name=junction_name,
            current_congestion_level=baseline_current,
            predicted_congestion_level=pred_label,
            prediction_horizon=f"{horizon_min}m",
            horizon_minutes=horizon_min,
            model_confidence=confidence,
            is_demo=self._is_demo,
            demo_tag=DEMO_TAG if self._is_demo else None,
            model_type=self.model_type,
            is_calibrated=self._is_calibrated,
            analysis={**ctx, "classes": self._classes},
            timestamp=now,
        )


class XGBoostCongestionPredictor(BaseCongestionPredictor):
    """Optional XGBoost predictor wrapper with graceful import fallback."""

    def __init__(self, calibrate: bool = True, is_demo: bool = False, random_state: int = 42) -> None:
        if not XGBOOST_AVAILABLE or xgb is None:
            raise ImportError(
                "xgboost is not installed. Install xgboost or use SklearnCongestionPredictor / RuleBasedBaselinePredictor."
            )
        self._calibrate_requested = calibrate
        self._is_demo = is_demo
        self._random_state = random_state
        self._model: Any = None
        self._is_fitted = False
        self._is_calibrated = False
        self._label_to_idx: dict[str, int] = {}
        self._idx_to_label: dict[int, str] = {}

    @property
    def model_type(self) -> str:
        suffix = "calibrated" if self._is_calibrated else "uncalibrated"
        return f"xgboost_{suffix}"

    @property
    def is_demo(self) -> bool:
        return self._is_demo

    @property
    def is_calibrated(self) -> bool:
        return self._is_calibrated

    def fit(self, X, y: Sequence[str]) -> "XGBoostCongestionPredictor":
        X_arr = np.asarray(X, dtype=float)
        labels = [str(label).upper() for label in y]
        if len(X_arr) == 0 or len(X_arr) != len(labels):
            raise ValueError("X and y must be non-empty and have matching lengths.")

        unique_labels = sorted(set(labels))
        self._label_to_idx = {lbl: idx for idx, lbl in enumerate(unique_labels)}
        self._idx_to_label = {idx: lbl for lbl, idx in self._label_to_idx.items()}
        y_idx = np.array([self._label_to_idx[lbl] for lbl in labels], dtype=int)

        base = xgb.XGBClassifier(
            n_estimators=100,
            max_depth=4,
            learning_rate=0.1,
            random_state=self._random_state,
            eval_metric="mlogloss",
        )
        if self._calibrate_requested:
            _, counts = np.unique(y_idx, return_counts=True)
            min_class_count = int(counts.min())
            if min_class_count < 2:
                raise ValueError("Calibrated fitting requires at least 2 samples per class.")
            cv_folds = min(3, min_class_count)
            self._model = CalibratedClassifierCV(estimator=base, cv=cv_folds, method="sigmoid")
            self._model.fit(X_arr, y_idx)
            self._is_calibrated = True
        else:
            self._model = base
            self._model.fit(X_arr, y_idx)
            self._is_calibrated = False

        self._is_fitted = True
        return self

    def predict(self, traffic_input: TrafficFeatureInput) -> CongestionPredictionResult:
        if not self._is_fitted or self._model is None:
            raise ModelNotFittedError(
                "XGBoostCongestionPredictor must be fitted on real labeled data before calling predict()."
            )

        now = datetime.now(timezone.utc)
        vector, ctx = extract_feature_vector(traffic_input, reference_dt=now)
        X_row = vector.reshape(1, -1)

        pred_idx = int(self._model.predict(X_row)[0])
        pred_label = self._idx_to_label[pred_idx]
        confidence: Optional[float] = None
        if self._is_calibrated and hasattr(self._model, "predict_proba"):
            probs = self._model.predict_proba(X_row)[0]
            confidence = round(float(np.max(probs)), 4)

        baseline_current = RuleBasedBaselinePredictor._score_to_level(
            float(np.clip(0.55 * (ctx["weighted_load"] / 100.0) + 0.45 * (ctx["road_occupancy_ratio"] / 0.75), 0.0, 1.0))
        )
        horizon_min = ctx["horizon_minutes"]
        junction_name = traffic_input.junction_name or traffic_input.junction_id

        return CongestionPredictionResult(
            junction_id=traffic_input.junction_id,
            junction_name=junction_name,
            current_congestion_level=baseline_current,
            predicted_congestion_level=pred_label,
            prediction_horizon=f"{horizon_min}m",
            horizon_minutes=horizon_min,
            model_confidence=confidence,
            is_demo=self._is_demo,
            demo_tag=DEMO_TAG if self._is_demo else None,
            model_type=self.model_type,
            is_calibrated=self._is_calibrated,
            analysis=ctx,
            timestamp=now,
        )


class TrafficIntelligenceEngine:
    """Facade managing the active congestion predictor (baseline by default)."""

    def __init__(self, predictor: Optional[BaseCongestionPredictor] = None) -> None:
        self._predictor: BaseCongestionPredictor = predictor or RuleBasedBaselinePredictor()

    @property
    def predictor(self) -> BaseCongestionPredictor:
        return self._predictor

    def set_predictor(self, predictor: BaseCongestionPredictor) -> None:
        """Swap the active congestion predictor at runtime."""
        self._predictor = predictor

    def predict(self, traffic_input: TrafficFeatureInput) -> CongestionPredictionResult:
        """Run current classification and short-term congestion prediction."""
        return self._predictor.predict(traffic_input)

    def predict_from_video_summary(
        self,
        summary_doc: Mapping[str, Any],
        junction_id: Optional[str] = None,
        junction_name: Optional[str] = None,
        historical_observations: Sequence[Mapping[str, Any] | HistoricalObservation] = (),
        time_of_day: Optional[int | float | str] = None,
        day_of_week: Optional[int | str] = None,
        horizon_minutes: int = 30,
    ) -> CongestionPredictionResult:
        """Extract metrics from a video_detection_summaries record and predict congestion."""
        metrics = extract_metrics_from_video_summary(summary_doc)
        resolved_junction_id = junction_id or metrics.camera_id or "unknown-junction"
        traffic_input = TrafficFeatureInput(
            junction_id=resolved_junction_id,
            junction_name=junction_name or resolved_junction_id,
            vehicle_count=metrics.vehicle_count,
            vehicle_category_distribution=metrics.vehicle_category_distribution,
            road_occupancy=metrics.road_occupancy,
            historical_observations=historical_observations,
            time_of_day=time_of_day,
            day_of_week=day_of_week,
            horizon_minutes=horizon_minutes,
        )
        return self.predict(traffic_input)


traffic_intelligence_engine = TrafficIntelligenceEngine()
