"""Traffic congestion classification, junction stats, and prediction service."""

from datetime import datetime, timedelta, timezone
from typing import Any

from bson import ObjectId
from pymongo import DESCENDING
from pymongo.database import Database

from app.core.exceptions import NotFoundException
from app.models.domain import CongestionLevel
from app.repositories import TrafficLogRepository, TrafficPredictionRepository
from app.schemas.traffic import (
    JunctionTrafficStats,
    PredictionRecordCreate,
    PredictionRecordOut,
    TrafficClassificationIn,
    TrafficIntelligencePredictRequest,
    TrafficIntelligencePredictResponse,
    TrafficRecordOut,
)
from app.services.traffic_intelligence_engine import (
    BaseCongestionPredictor,
    TrafficFeatureInput,
    TrafficIntelligenceEngine,
    extract_metrics_from_video_summary,
    normalize_road_occupancy,
    traffic_intelligence_engine,
)
from app.services.websocket_manager import ws_manager


def classify_congestion(
    vehicle_count: int,
    average_speed_kmh: float,
    occupancy_percent: float = 0.0,
) -> CongestionLevel:
    """Classify traffic density into Low, Medium, or High congestion."""
    if average_speed_kmh < 22.0 or occupancy_percent >= 70.0 or vehicle_count >= 120:
        return CongestionLevel.HIGH
    if average_speed_kmh < 42.0 or occupancy_percent >= 40.0 or vehicle_count >= 50:
        return CongestionLevel.MEDIUM
    return CongestionLevel.LOW


def _extract_vehicle_count(doc: dict[str, Any]) -> int:
    if doc.get("vehicle_count") is not None:
        return int(doc["vehicle_count"])
    counts = doc.get("vehicle_counts")
    if isinstance(counts, dict):
        if counts.get("total") is not None:
            return int(counts["total"])
        return sum(int(v) for v in counts.values() if isinstance(v, (int, float)))
    return 0


def _extract_speed(doc: dict[str, Any]) -> float:
    if doc.get("average_speed_kmh") is not None:
        return float(doc["average_speed_kmh"])
    if doc.get("avg_speed_kmh") is not None:
        return float(doc["avg_speed_kmh"])
    return 0.0


def _extract_occupancy(doc: dict[str, Any]) -> float:
    if doc.get("occupancy_percent") is not None:
        return float(doc["occupancy_percent"])
    if doc.get("road_occupancy") is not None:
        return float(doc["road_occupancy"])
    return 0.0


def _to_traffic_record_out(doc: dict[str, Any]) -> TrafficRecordOut:
    """Convert a MongoDB traffic_logs or traffic_records document into TrafficRecordOut."""
    return TrafficRecordOut(
        id=str(doc.get("id") or doc.get("_id")),
        camera_id=doc["camera_id"],
        junction_name=doc["junction_name"],
        corridor=doc.get("corridor", "bhubaneswar-primary"),
        vehicle_count=_extract_vehicle_count(doc),
        average_speed_kmh=_extract_speed(doc),
        occupancy_percent=_extract_occupancy(doc),
        congestion_level=CongestionLevel(str(doc["congestion_level"]).lower()),
        recorded_at=doc.get("recorded_at") or doc.get("timestamp") or datetime.now(timezone.utc),
        demo_tag=doc.get("demo_tag"),
    )


def _to_prediction_out(doc: dict[str, Any]) -> PredictionRecordOut:
    """Convert a MongoDB prediction document into PredictionRecordOut."""
    return PredictionRecordOut(
        id=str(doc.get("id") or doc.get("_id")),
        junction_name=doc.get("junction_name") or doc.get("junction_id") or "Unknown",
        corridor=doc.get("corridor", "bhubaneswar-primary"),
        horizon_minutes=int(doc.get("horizon_minutes", 30)),
        predicted_congestion=CongestionLevel(str(doc["predicted_congestion"]).lower()),
        predicted_speed_kmh=float(doc.get("predicted_speed_kmh", 0.0)),
        predicted_volume=int(doc.get("predicted_volume", 0)),
        confidence=float(doc.get("confidence", doc.get("model_confidence", 0.75))),
        factors=list(doc.get("factors", [])),
        target_time=doc.get("target_time") or doc.get("created_at") or datetime.now(timezone.utc),
        created_at=doc.get("created_at") or datetime.now(timezone.utc),
        demo_tag=doc.get("demo_tag"),
    )


def record_traffic(db: Database, payload: TrafficClassificationIn) -> TrafficRecordOut:
    """Classify and persist a traffic telemetry record via TrafficLogRepository."""
    repo = TrafficLogRepository(db)
    level = payload.congestion_level or classify_congestion(
        vehicle_count=payload.vehicle_count,
        average_speed_kmh=payload.average_speed_kmh,
        occupancy_percent=payload.occupancy_percent,
    )
    recorded_at = payload.recorded_at or datetime.now(timezone.utc)

    doc: dict[str, Any] = {
        "camera_id": payload.camera_id,
        "junction_id": payload.junction_name,
        "junction_name": payload.junction_name,
        "corridor": payload.corridor,
        "vehicle_counts": {"total": payload.vehicle_count},
        "vehicle_count": payload.vehicle_count,
        "road_occupancy": payload.occupancy_percent,
        "occupancy_percent": payload.occupancy_percent,
        "avg_speed_kmh": payload.average_speed_kmh,
        "average_speed_kmh": payload.average_speed_kmh,
        "congestion_level": level.value,
        "recorded_at": recorded_at,
        "timestamp": recorded_at,
        "demo_tag": None,
    }
    created = repo.record_log(doc)
    legacy_doc = dict(doc)
    if ObjectId.is_valid(str(created["id"])):
        legacy_doc["_id"] = ObjectId(str(created["id"]))
    db["traffic_records"].insert_one(legacy_doc)
    return _to_traffic_record_out(created)


def get_live_traffic(
    db: Database,
    corridor: str | None = None,
    congestion_level: CongestionLevel | None = None,
    limit: int = 100,
    skip: int = 0,
) -> list[TrafficRecordOut]:
    """Return recent traffic records representing the live corridor view."""
    repo = TrafficLogRepository(db)
    query: dict[str, Any] = {}
    if corridor:
        query["corridor"] = corridor
    if congestion_level is not None:
        query["congestion_level"] = congestion_level.value

    docs = repo.find_many(query, sort=[("recorded_at", DESCENDING)], skip=skip, limit=limit)
    if not docs:
        cursor = (
            db["traffic_records"]
            .find(query)
            .sort("recorded_at", DESCENDING)
            .skip(skip)
            .limit(limit)
        )
        docs = list(cursor)
    return [_to_traffic_record_out(doc) for doc in docs]


def get_junction_stats(db: Database, corridor: str | None = None) -> list[JunctionTrafficStats]:
    """Aggregate live traffic statistics grouped by junction."""
    repo = TrafficLogRepository(db)
    query: dict[str, Any] = {}
    if corridor:
        query["corridor"] = corridor

    docs = repo.find_many(query, sort=[("recorded_at", DESCENDING)], limit=0)
    if not docs:
        docs = list(db["traffic_records"].find(query).sort("recorded_at", DESCENDING))

    grouped: dict[tuple[str, str], dict[str, Any]] = {}

    for doc in docs:
        j_name = doc["junction_name"]
        c_name = doc.get("corridor", "bhubaneswar-primary")
        key = (j_name, c_name)
        recorded_at = doc.get("recorded_at") or doc.get("timestamp") or datetime.now(timezone.utc)

        if key not in grouped:
            grouped[key] = {
                "junction_name": j_name,
                "corridor": c_name,
                "vehicle_counts": [],
                "speeds": [],
                "occupancies": [],
                "cameras": set(),
                "last_updated": recorded_at,
            }

        entry = grouped[key]
        entry["vehicle_counts"].append(_extract_vehicle_count(doc))
        entry["speeds"].append(_extract_speed(doc))
        entry["occupancies"].append(_extract_occupancy(doc))
        if doc.get("camera_id"):
            entry["cameras"].add(doc["camera_id"])
        if recorded_at > entry["last_updated"]:
            entry["last_updated"] = recorded_at

    results: list[JunctionTrafficStats] = []
    for entry in grouped.values():
        avg_count = round(sum(entry["vehicle_counts"]) / len(entry["vehicle_counts"]))
        avg_speed = round(sum(entry["speeds"]) / len(entry["speeds"]), 2)
        avg_occ = round(sum(entry["occupancies"]) / len(entry["occupancies"]), 2)
        results.append(
            JunctionTrafficStats(
                junction_name=entry["junction_name"],
                corridor=entry["corridor"],
                congestion_level=classify_congestion(avg_count, avg_speed, avg_occ),
                vehicle_count=avg_count,
                average_speed_kmh=avg_speed,
                occupancy_percent=avg_occ,
                camera_count=len(entry["cameras"]),
                last_updated=entry["last_updated"],
            )
        )
    return results


def create_prediction(db: Database, payload: PredictionRecordCreate) -> PredictionRecordOut:
    """Persist a short-term traffic congestion prediction record via TrafficPredictionRepository."""
    repo = TrafficPredictionRepository(db)
    now = datetime.now(timezone.utc)
    target_time = payload.target_time or (now + timedelta(minutes=payload.horizon_minutes))

    doc: dict[str, Any] = {
        "camera_id": payload.junction_name,
        "junction_id": payload.junction_name,
        "junction_name": payload.junction_name,
        "corridor": payload.corridor,
        "horizon_minutes": payload.horizon_minutes,
        "predicted_congestion": payload.predicted_congestion.value,
        "predicted_speed_kmh": payload.predicted_speed_kmh,
        "predicted_volume": payload.predicted_volume,
        "confidence": payload.confidence,
        "factors": list(payload.factors),
        "target_time": target_time,
        "created_at": now,
        "demo_tag": None,
    }
    created = repo.record_prediction(doc)
    return _to_prediction_out(created)


def list_predictions(
    db: Database,
    junction_name: str | None = None,
    corridor: str | None = None,
    limit: int = 50,
    skip: int = 0,
) -> list[PredictionRecordOut]:
    """List traffic congestion prediction records."""
    repo = TrafficPredictionRepository(db)
    query: dict[str, Any] = {"predicted_congestion": {"$exists": True}}
    if junction_name:
        query["junction_name"] = junction_name
    if corridor:
        query["corridor"] = corridor

    docs = repo.find_many(query, sort=[("target_time", DESCENDING)], skip=skip, limit=limit)
    if not docs:
        legacy_query: dict[str, Any] = {}
        if junction_name:
            legacy_query["junction_name"] = junction_name
        if corridor:
            legacy_query["corridor"] = corridor
        docs = list(
            db["prediction_records"]
            .find(legacy_query)
            .sort("target_time", DESCENDING)
            .skip(skip)
            .limit(limit)
        )
    return [_to_prediction_out(doc) for doc in docs]


async def broadcast_traffic_update(event_type: str, payload: dict[str, Any]) -> None:
    """Broadcast a traffic telemetry event to WebSocket subscribers on the 'traffic' channel."""
    await ws_manager.broadcast_event("traffic", event_type, payload)


def _load_junction_history(db: Database, junction_id: str, junction_name: str, limit: int = 50) -> list[dict[str, Any]]:
    """Load recent historical traffic observations for a junction from MongoDB."""
    repo = TrafficLogRepository(db)
    docs = repo.find_many(
        {"$or": [{"junction_id": junction_id}, {"junction_name": junction_name}]},
        sort=[("recorded_at", DESCENDING)],
        limit=limit,
    )
    if not docs:
        docs = list(
            db["traffic_records"]
            .find({"$or": [{"junction_id": junction_id}, {"junction_name": junction_name}]})
            .sort("recorded_at", DESCENDING)
            .limit(limit)
        )

    history: list[dict[str, Any]] = []
    for doc in docs:
        history.append(
            {
                "vehicle_count": _extract_vehicle_count(doc),
                "occupancy_percent": _extract_occupancy(doc),
                "average_speed_kmh": doc.get("average_speed_kmh", doc.get("avg_speed_kmh")),
                "congestion_level": doc.get("congestion_level"),
                "timestamp": doc.get("recorded_at") or doc.get("timestamp"),
            }
        )
    return history


def _to_intelligence_prediction_out(doc: dict[str, Any]) -> TrafficIntelligencePredictResponse:
    """Convert a MongoDB traffic_predictions document into TrafficIntelligencePredictResponse."""
    return TrafficIntelligencePredictResponse(
        prediction_id=str(doc.get("id") or doc.get("_id") or doc.get("prediction_id")),
        traffic_record_id=doc.get("traffic_record_id"),
        junction_id=doc["junction_id"],
        junction_name=doc.get("junction_name") or doc["junction_id"],
        current_congestion_level=str(doc["current_congestion_level"]).upper(),
        predicted_congestion_level=str(doc["predicted_congestion_level"]).upper(),
        prediction_horizon=doc["prediction_horizon"],
        horizon_minutes=int(doc["horizon_minutes"]),
        model_confidence=doc.get("model_confidence"),
        is_demo=bool(doc.get("is_demo", True)),
        demo_tag=doc.get("demo_tag"),
        model_type=doc.get("model_type", "rule_based_baseline"),
        is_calibrated=bool(doc.get("is_calibrated", False)),
        analysis=dict(doc.get("analysis", {})),
        video_summary_id=doc.get("video_summary_id"),
        timestamp=doc.get("timestamp") or doc.get("created_at") or datetime.now(timezone.utc),
    )


def predict_traffic_intelligence(
    db: Database,
    payload: TrafficIntelligencePredictRequest,
    predictor: BaseCongestionPredictor | None = None,
) -> TrafficIntelligencePredictResponse:
    """Run traffic intelligence classification & prediction and persist to MongoDB."""
    traffic_repo = TrafficLogRepository(db)
    pred_repo = TrafficPredictionRepository(db)
    engine = TrafficIntelligenceEngine(predictor=predictor) if predictor is not None else traffic_intelligence_engine
    effective_junction_name = payload.junction_name or payload.junction_id

    if payload.historical_observations is not None:
        history = [
            obs.model_dump() if hasattr(obs, "model_dump") else dict(obs)
            for obs in payload.historical_observations
        ]
    else:
        history = _load_junction_history(db, payload.junction_id, effective_junction_name)

    effective_camera_id = payload.camera_id
    effective_vehicle_count = payload.vehicle_count
    effective_road_occupancy = payload.road_occupancy

    if payload.video_summary_id:
        summary_doc = db["video_detection_summaries"].find_one({"summary_id": payload.video_summary_id})
        if not summary_doc:
            raise NotFoundException(f"Video detection summary '{payload.video_summary_id}' not found")
        metrics = extract_metrics_from_video_summary(summary_doc)
        effective_vehicle_count = metrics.vehicle_count
        effective_road_occupancy = metrics.road_occupancy
        if not effective_camera_id:
            effective_camera_id = metrics.camera_id
        result = engine.predict_from_video_summary(
            summary_doc=summary_doc,
            junction_id=payload.junction_id,
            junction_name=effective_junction_name,
            historical_observations=history,
            time_of_day=payload.time_of_day,
            day_of_week=payload.day_of_week,
            horizon_minutes=payload.horizon_minutes,
        )
    else:
        feature_input = TrafficFeatureInput(
            junction_id=payload.junction_id,
            junction_name=effective_junction_name,
            vehicle_count=payload.vehicle_count,
            vehicle_category_distribution=payload.vehicle_category_distribution.model_dump(),
            road_occupancy=payload.road_occupancy,
            historical_observations=history,
            time_of_day=payload.time_of_day,
            day_of_week=payload.day_of_week,
            horizon_minutes=payload.horizon_minutes,
            average_speed_kmh=payload.average_speed_kmh,
        )
        result = engine.predict(feature_input)

    occupancy_percent = round(normalize_road_occupancy(effective_road_occupancy) * 100.0, 2)
    avg_speed = payload.average_speed_kmh if payload.average_speed_kmh is not None else 0.0
    traffic_doc: dict[str, Any] = {
        "camera_id": effective_camera_id or payload.junction_id,
        "junction_id": result.junction_id,
        "junction_name": result.junction_name,
        "corridor": payload.corridor,
        "vehicle_counts": {"total": effective_vehicle_count},
        "vehicle_count": effective_vehicle_count,
        "road_occupancy": occupancy_percent,
        "occupancy_percent": occupancy_percent,
        "avg_speed_kmh": avg_speed,
        "average_speed_kmh": avg_speed,
        "congestion_level": result.current_congestion_level.lower(),
        "recorded_at": result.timestamp,
        "timestamp": result.timestamp,
        "demo_tag": result.demo_tag,
        "video_summary_id": payload.video_summary_id,
    }
    created_traffic = traffic_repo.record_log(traffic_doc)
    traffic_record_id = str(created_traffic["id"])
    legacy_traffic_doc = dict(traffic_doc)
    if ObjectId.is_valid(traffic_record_id):
        legacy_traffic_doc["_id"] = ObjectId(traffic_record_id)
    db["traffic_records"].insert_one(legacy_traffic_doc)

    prediction_doc: dict[str, Any] = {
        "camera_id": effective_camera_id or payload.junction_id,
        "junction_id": result.junction_id,
        "junction_name": result.junction_name,
        "corridor": payload.corridor,
        "current_congestion_level": result.current_congestion_level,
        "predicted_congestion": result.predicted_congestion_level.lower(),
        "predicted_congestion_level": result.predicted_congestion_level,
        "prediction_horizon": result.prediction_horizon,
        "horizon_minutes": result.horizon_minutes,
        "target_time": result.timestamp + timedelta(minutes=result.horizon_minutes),
        "confidence": result.model_confidence if result.model_confidence is not None else 0.75,
        "model_confidence": result.model_confidence,
        "is_demo": result.is_demo,
        "demo_tag": result.demo_tag,
        "model_type": result.model_type,
        "is_calibrated": result.is_calibrated,
        "analysis": result.analysis,
        "video_summary_id": payload.video_summary_id,
        "traffic_record_id": traffic_record_id,
        "timestamp": result.timestamp,
        "created_at": result.timestamp,
    }
    created_pred = pred_repo.record_prediction(prediction_doc)
    return _to_intelligence_prediction_out(created_pred)


def list_intelligence_predictions(
    db: Database,
    junction_id: str | None = None,
    limit: int = 50,
    skip: int = 0,
) -> list[TrafficIntelligencePredictResponse]:
    """List persisted traffic intelligence predictions ordered by newest first."""
    pred_repo = TrafficPredictionRepository(db)
    query: dict[str, Any] = {"prediction_horizon": {"$exists": True}}
    if junction_id:
        query["junction_id"] = junction_id.strip()

    docs = pred_repo.find_many(query, sort=[("timestamp", DESCENDING)], skip=skip, limit=limit)
    return [_to_intelligence_prediction_out(doc) for doc in docs]
