"""Example script demonstrating Traffic Intelligence & Congestion Prediction outputs.

Run from ``backend/``:
    python examples/example_traffic_predictions.py
"""

from __future__ import annotations

import json
from pathlib import Path
import sys

import numpy as np

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.traffic_intelligence_engine import (
    FEATURE_NAMES,
    RuleBasedBaselinePredictor,
    SklearnCongestionPredictor,
    TrafficFeatureInput,
    TrafficIntelligenceEngine,
    traffic_intelligence_engine,
)


def main() -> None:
    print("=== 1. Rule-Based Baseline (DEMO, model_confidence=None) ===")
    scenarios = [
        (
            "LOW_CONGESTION",
            TrafficFeatureInput(
                junction_id="JUNC-BBSR-KIIT",
                junction_name="KIIT Square",
                vehicle_count=8,
                vehicle_category_distribution={"car": 5, "motorcycle": 3, "bus": 0, "truck": 0},
                road_occupancy=0.12,
                time_of_day=14,
                day_of_week="wednesday",
            ),
        ),
        (
            "MEDIUM_CONGESTION",
            TrafficFeatureInput(
                junction_id="JUNC-BBSR-MASTER",
                junction_name="Master Canteen Square",
                vehicle_count=38,
                vehicle_category_distribution={"car": 20, "motorcycle": 12, "bus": 4, "truck": 2},
                road_occupancy=0.46,
                historical_observations=[
                    {"vehicle_count": 30, "road_occupancy": 0.38},
                    {"vehicle_count": 34, "road_occupancy": 0.42},
                ],
                time_of_day=12,
                day_of_week="tuesday",
            ),
        ),
        (
            "HIGH_CONGESTION",
            TrafficFeatureInput(
                junction_id="JUNC-BBSR-RASULGARH",
                junction_name="Rasulgarh Square",
                vehicle_count=92,
                vehicle_category_distribution={"car": 40, "motorcycle": 24, "bus": 14, "truck": 14},
                road_occupancy=0.81,
                historical_observations=[
                    {"vehicle_count": 72, "road_occupancy": 0.65},
                    {"vehicle_count": 84, "road_occupancy": 0.74},
                ],
                time_of_day=18,
                day_of_week="friday",
            ),
        ),
    ]

    for label, feature_input in scenarios:
        res = traffic_intelligence_engine.predict(feature_input).to_dict()
        print(f"\n[{label}]")
        print(json.dumps(res, indent=2, default=str))

    print("\n=== 2. From Video Detection Summary ===")
    sample_video_summary = {
        "summary_id": "vid-demo-001",
        "camera_id": "CAM-BBSR-001",
        "unique_vehicle_count": 54,
        "unique_counts_by_class": {"car": 28, "motorcycle": 16, "bus": 6, "truck": 4},
        "avg_road_occupancy": 0.52,
        "max_road_occupancy": 0.71,
        "total_frames": 300,
        "duration_seconds": 10.0,
    }
    video_res = traffic_intelligence_engine.predict_from_video_summary(
        sample_video_summary,
        junction_id="JUNC-BBSR-JAYADEV",
        junction_name="Jayadev Vihar Square",
        time_of_day=18,
        day_of_week="monday",
    ).to_dict()
    print(json.dumps(video_res, indent=2, default=str))

    print("\n=== 3. Swappable Calibrated SklearnCongestionPredictor ===")
    rng = np.random.default_rng(42)
    n_features = len(FEATURE_NAMES)
    X = np.vstack(
        [
            rng.uniform(0.0, 15.0, size=(5, n_features)),
            rng.uniform(25.0, 45.0, size=(5, n_features)),
            rng.uniform(65.0, 100.0, size=(5, n_features)),
        ]
    )
    y = ["LOW"] * 5 + ["MEDIUM"] * 5 + ["HIGH"] * 5
    calibrated = SklearnCongestionPredictor(estimator_type="random_forest", calibrate=True).fit(X, y)
    ml_engine = TrafficIntelligenceEngine(predictor=RuleBasedBaselinePredictor())
    ml_engine.set_predictor(calibrated)
    ml_res = ml_engine.predict(scenarios[2][1]).to_dict()
    print(json.dumps(ml_res, indent=2, default=str))


if __name__ == "__main__":
    main()
