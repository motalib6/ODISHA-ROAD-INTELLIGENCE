"""Tests for the Traffic Intelligence & Congestion Prediction Engine and API."""

from datetime import datetime, timezone

from bson import ObjectId
from fastapi.testclient import TestClient
import numpy as np
import pytest
from pymongo.database import Database

from app.services import traffic_service
from app.services.traffic_intelligence_engine import (
    FEATURE_NAMES,
    ModelNotFittedError,
    RuleBasedBaselinePredictor,
    SklearnCongestionPredictor,
    TrafficFeatureInput,
    TrafficIntelligenceEngine,
    VehicleCategoryDistribution,
)
from app.schemas.traffic import TrafficIntelligencePredictRequest


def test_rule_based_baseline_low_medium_high_and_demo_marker() -> None:
    """RuleBasedBaselinePredictor classifies LOW, MEDIUM, HIGH and marks DEMO with model_confidence=None."""
    engine = TrafficIntelligenceEngine(predictor=RuleBasedBaselinePredictor())

    low_res = engine.predict(
        TrafficFeatureInput(
            junction_id="JUNC-BBSR-01",
            junction_name="Jayadev Vihar",
            vehicle_count=6,
            vehicle_category_distribution={"car": 4, "motorcycle": 2, "bus": 0, "truck": 0},
            road_occupancy=0.10,
            time_of_day=14,
            day_of_week="wednesday",
        )
    )
    assert low_res.current_congestion_level == "LOW"
    assert low_res.predicted_congestion_level == "LOW"
    assert low_res.is_demo is True
    assert low_res.demo_tag == "DEMO"
    assert low_res.model_type == "rule_based_baseline"
    assert low_res.model_confidence is None

    med_res = engine.predict(
        TrafficFeatureInput(
            junction_id="JUNC-BBSR-02",
            junction_name="Master Canteen",
            vehicle_count=38,
            vehicle_category_distribution={"car": 20, "motorcycle": 12, "bus": 4, "truck": 2},
            road_occupancy=0.45,
            time_of_day=12,
            day_of_week="tuesday",
        )
    )
    assert med_res.current_congestion_level == "MEDIUM"
    assert med_res.predicted_congestion_level in {"MEDIUM", "HIGH"}
    assert med_res.is_demo is True
    assert med_res.model_confidence is None

    high_res = engine.predict(
        TrafficFeatureInput(
            junction_id="JUNC-BBSR-03",
            junction_name="Rasulgarh Square",
            vehicle_count=95,
            vehicle_category_distribution={"car": 40, "motorcycle": 25, "bus": 15, "truck": 15},
            road_occupancy=0.82,
            historical_observations=[
                {"vehicle_count": 70, "road_occupancy": 0.65},
                {"vehicle_count": 82, "road_occupancy": 0.74},
                {"vehicle_count": 90, "road_occupancy": 0.80},
            ],
            time_of_day=18,
            day_of_week="friday",
        )
    )
    assert high_res.current_congestion_level == "HIGH"
    assert high_res.predicted_congestion_level == "HIGH"
    assert high_res.is_demo is True
    assert high_res.model_confidence is None
    assert high_res.analysis["history"]["count"] == 3
    assert high_res.analysis["history"]["volume_delta"] > 0


def test_replaceable_sklearn_predictor_calibration_contract() -> None:
    """SklearnCongestionPredictor requires fit() and only emits model_confidence when calibrated."""
    unfitted = SklearnCongestionPredictor()
    sample_input = TrafficFeatureInput(
        junction_id="JUNC-CTC-01",
        vehicle_count=30,
        vehicle_category_distribution=VehicleCategoryDistribution(car=18, motorcycle=8, bus=2, truck=2),
        road_occupancy=0.40,
        time_of_day=9,
        day_of_week=1,
    )
    with pytest.raises(ModelNotFittedError):
        unfitted.predict(sample_input)

    # Build a small labeled feature matrix matching FEATURE_NAMES width (15)
    rng = np.random.default_rng(42)
    n_features = len(FEATURE_NAMES)
    X_low = rng.uniform(0.0, 15.0, size=(6, n_features))
    X_med = rng.uniform(25.0, 45.0, size=(6, n_features))
    X_high = rng.uniform(65.0, 100.0, size=(6, n_features))
    X = np.vstack([X_low, X_med, X_high])
    y = ["LOW"] * 6 + ["MEDIUM"] * 6 + ["HIGH"] * 6

    uncalibrated = SklearnCongestionPredictor(estimator_type="logistic_regression", calibrate=False)
    uncalibrated.fit(X, y)
    res_uncal = uncalibrated.predict(sample_input)
    assert res_uncal.is_calibrated is False
    assert res_uncal.model_confidence is None
    assert res_uncal.predicted_congestion_level in {"LOW", "MEDIUM", "HIGH"}

    calibrated = SklearnCongestionPredictor(estimator_type="random_forest", calibrate=True)
    calibrated.fit(X, y)
    engine = TrafficIntelligenceEngine(predictor=RuleBasedBaselinePredictor())
    engine.set_predictor(calibrated)
    res_cal = engine.predict(sample_input)
    assert res_cal.is_calibrated is True
    assert res_cal.model_confidence is not None
    assert 0.0 <= res_cal.model_confidence <= 1.0
    assert res_cal.predicted_congestion_level in {"LOW", "MEDIUM", "HIGH"}


def test_api_predict_persists_mongodb_and_lists_predictions(
    client: TestClient,
    mock_db: Database,
) -> None:
    """POST /traffic/intelligence/predict persists traffic_records & traffic_predictions and GET lists them."""
    payload = {
        "junction_id": "JUNC-JAYADEV-01",
        "junction_name": "Jayadev Vihar Square",
        "corridor": "NH-16 Bhubaneswar-Cuttack",
        "camera_id": "CAM-BBSR-001",
        "vehicle_count": 48,
        "vehicle_category_distribution": {"car": 26, "motorcycle": 14, "bus": 5, "truck": 3},
        "road_occupancy": 52.0,
        "time_of_day": 18,
        "day_of_week": "monday",
        "horizon_minutes": 30,
    }
    resp = client.post("/api/v1/traffic/intelligence/predict", json=payload)
    assert resp.status_code == 200, resp.text
    body = resp.json()

    assert body["junction_id"] == "JUNC-JAYADEV-01"
    assert body["junction_name"] == "Jayadev Vihar Square"
    assert body["current_congestion_level"] in {"LOW", "MEDIUM", "HIGH"}
    assert body["predicted_congestion_level"] in {"LOW", "MEDIUM", "HIGH"}
    assert body["prediction_horizon"] == "30m"
    assert body["is_demo"] is True
    assert body["demo_tag"] == "DEMO"
    assert body["model_confidence"] is None
    assert body["prediction_id"] is not None
    assert body["traffic_record_id"] is not None

    # Verify MongoDB persistence in both collections
    pred_doc = mock_db["traffic_predictions"].find_one({"_id": ObjectId(body["prediction_id"])})
    assert pred_doc is not None
    assert pred_doc["junction_id"] == "JUNC-JAYADEV-01"
    assert pred_doc["predicted_congestion_level"] == body["predicted_congestion_level"]

    rec_doc = mock_db["traffic_records"].find_one({"_id": ObjectId(body["traffic_record_id"])})
    assert rec_doc is not None
    assert rec_doc["junction_name"] == "Jayadev Vihar Square"

    # List endpoint
    list_resp = client.get("/api/v1/traffic/intelligence/predictions?junction_id=JUNC-JAYADEV-01")
    assert list_resp.status_code == 200
    items = list_resp.json()
    assert len(items) >= 1
    assert any(item["prediction_id"] == body["prediction_id"] for item in items)


def test_api_predict_from_video_detection_summary(
    client: TestClient,
    mock_db: Database,
) -> None:
    """POST /traffic/intelligence/predict pulls metrics from video_detection_summaries when video_summary_id is set."""
    mock_db["video_detection_summaries"].insert_one(
        {
            "summary_id": "vid-real-999",
            "camera_id": "CAM-BBSR-001",
            "total_frames": 120,
            "processed_frames": 60,
            "fps": 30.0,
            "frame_width": 1280,
            "frame_height": 720,
            "duration_seconds": 4.0,
            "unique_vehicle_count": 68,
            "unique_counts_by_class": {"car": 35, "motorcycle": 18, "bus": 8, "truck": 7},
            "total_detections": 410,
            "per_frame_counts": [
                {"frame_number": 1, "timestamp": "2026-12-02T08:00:00Z", "vehicle_count": 12, "road_occupancy": 0.48, "counts_by_class": {"car": 6, "motorcycle": 4, "bus": 1, "truck": 1}},
            ],
            "avg_road_occupancy": 0.64,
            "max_road_occupancy": 0.78,
            "device_requested": "cpu",
            "device_used": "cpu",
            "model_name": "yolov8n.pt",
            "annotated_video_path": "outputs/annotated_videos/vid-real-999_annotated.mp4",
            "annotated_video_url": "/api/v1/vehicles/annotated-videos/vid-real-999_annotated.mp4",
            "created_at": datetime.now(timezone.utc),
        }
    )

    resp = client.post(
        "/api/v1/traffic/intelligence/predict",
        json={
            "junction_id": "JUNC-VANI-01",
            "junction_name": "Vani Vihar",
            "video_summary_id": "vid-real-999",
            "time_of_day": 18,
            "day_of_week": "friday",
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["video_summary_id"] == "vid-real-999"
    assert body["analysis"]["effective_vehicle_count"] == 68
    assert body["analysis"]["road_occupancy_ratio"] == pytest.approx(0.64, abs=1e-3)
    assert body["predicted_congestion_level"] in {"MEDIUM", "HIGH"}

    # Missing video_summary_id -> 404
    missing_resp = client.post(
        "/api/v1/traffic/intelligence/predict",
        json={"junction_id": "JUNC-VANI-01", "video_summary_id": "vid-missing-000"},
    )
    assert missing_resp.status_code == 404


def test_service_accepts_swapped_predictor(mock_db: Database) -> None:
    """traffic_service.predict_traffic_intelligence accepts a custom/calibrated predictor."""
    rng = np.random.default_rng(7)
    X = np.vstack([rng.uniform(0, 10, (4, len(FEATURE_NAMES))), rng.uniform(70, 95, (4, len(FEATURE_NAMES)))])
    y = ["LOW"] * 4 + ["HIGH"] * 4
    calibrated = SklearnCongestionPredictor(estimator_type="logistic_regression", calibrate=True).fit(X, y)

    req = TrafficIntelligencePredictRequest(
        junction_id="JUNC-KHANDAGIRI-01",
        junction_name="Khandagiri Square",
        vehicle_count=80,
        vehicle_category_distribution={"car": 45, "motorcycle": 20, "bus": 10, "truck": 5},
        road_occupancy=75.0,
    )
    res = traffic_service.predict_traffic_intelligence(mock_db, req, predictor=calibrated)
    assert res.is_calibrated is True
    assert res.model_confidence is not None
    assert 0.0 <= res.model_confidence <= 1.0
