"""Idempotent DEMO seed data for Odisha Road Intelligence (no fake accidents)."""

from datetime import datetime, timedelta, timezone
from typing import Any

from pymongo.database import Database

from app.core.logging import get_logger
from app.core.security import hash_password
from app.models.domain import CameraStatus, CongestionLevel, DEMO_TAG, UserRole
from app.schemas.common import GeoJSONPoint

logger = get_logger(__name__)


def seed_demo_data(db: Database) -> dict[str, int]:
    """Seed clearly labeled DEMO data without overwriting existing records.

    Seeds: `users`, `cameras` (GeoJSON Point location), `vehicle_detections`,
    `traffic_logs` (and legacy `traffic_records`), `traffic_predictions`,
    `routes`, `notifications`, and `audit_logs`.

    NOTE: Never seeds fake `accident_incidents` or `emergency_events`, and never
    deletes or replaces existing records.
    """
    now = datetime.now(timezone.utc)
    counts: dict[str, int] = {
        "users": 0,
        "cameras": 0,
        "vehicle_detections": 0,
        "traffic_logs": 0,
        "traffic_records": 0,
        "traffic_predictions": 0,
        "routes": 0,
        "notifications": 0,
        "audit_logs": 0,
    }

    demo_users: list[dict[str, Any]] = [
        {
            "username": "admin",
            "full_name": "DEMO Administrator",
            "email": "admin@odisharoad.demo",
            "hashed_password": hash_password("admin123"),
            "role": UserRole.ADMIN.value,
            "is_active": True,
            "demo_tag": DEMO_TAG,
            "created_at": now,
            "updated_at": now,
        },
        {
            "username": "operator",
            "full_name": "DEMO Traffic Operator",
            "email": "operator@odisharoad.demo",
            "hashed_password": hash_password("operator123"),
            "role": UserRole.OPERATOR.value,
            "is_active": True,
            "demo_tag": DEMO_TAG,
            "created_at": now,
            "updated_at": now,
        },
    ]
    for user in demo_users:
        res = db["users"].update_one(
            {"username": user["username"]},
            {"$setOnInsert": user},
            upsert=True,
        )
        if res.upserted_id is not None:
            counts["users"] += 1

    demo_cameras: list[dict[str, Any]] = [
        {
            "camera_id": "CAM-BBSR-001",
            "name": "Jayadev Vihar NH-16 North",
            "location": GeoJSONPoint.from_lat_lon(20.2995, 85.8245).model_dump(),
            "junction_name": "Jayadev Vihar",
            "corridor": "NH-16 Bhubaneswar-Cuttack",
            "city": "Bhubaneswar",
            "district": "Khordha",
            "stream_url": "rtsp://demo.odisharoad.local/cam-bbsr-001",
            "status": CameraStatus.ONLINE.value,
            "fps": 30,
            "resolution": "1920x1080",
            "ai_enabled": True,
            "tags": ["nh16", "smart-city", DEMO_TAG.lower()],
            "demo_tag": DEMO_TAG,
            "last_heartbeat": now,
            "created_at": now,
            "updated_at": now,
        },
        {
            "camera_id": "CAM-BBSR-002",
            "name": "Rasulgarh Square Overpass",
            "location": GeoJSONPoint.from_lat_lon(20.2902, 85.8624).model_dump(),
            "junction_name": "Rasulgarh Square",
            "corridor": "NH-16 Bhubaneswar-Cuttack",
            "city": "Bhubaneswar",
            "district": "Khordha",
            "stream_url": "rtsp://demo.odisharoad.local/cam-bbsr-002",
            "status": CameraStatus.ONLINE.value,
            "fps": 30,
            "resolution": "1920x1080",
            "ai_enabled": True,
            "tags": ["nh16", "junction", DEMO_TAG.lower()],
            "demo_tag": DEMO_TAG,
            "last_heartbeat": now,
            "created_at": now,
            "updated_at": now,
        },
        {
            "camera_id": "CAM-BBSR-003",
            "name": "Master Canteen Janpath",
            "location": GeoJSONPoint.from_lat_lon(20.2689, 85.8436).model_dump(),
            "junction_name": "Master Canteen",
            "corridor": "Janpath Arterial",
            "city": "Bhubaneswar",
            "district": "Khordha",
            "stream_url": "rtsp://demo.odisharoad.local/cam-bbsr-003",
            "status": CameraStatus.ONLINE.value,
            "fps": 25,
            "resolution": "1920x1080",
            "ai_enabled": True,
            "tags": ["janpath", "urban", DEMO_TAG.lower()],
            "demo_tag": DEMO_TAG,
            "last_heartbeat": now,
            "created_at": now,
            "updated_at": now,
        },
        {
            "camera_id": "CAM-CTC-001",
            "name": "Badambadi Bus Terminus Gate",
            "location": GeoJSONPoint.from_lat_lon(20.4625, 85.8830).model_dump(),
            "junction_name": "Badambadi",
            "corridor": "NH-16 Bhubaneswar-Cuttack",
            "city": "Cuttack",
            "district": "Cuttack",
            "stream_url": "rtsp://demo.odisharoad.local/cam-ctc-001",
            "status": CameraStatus.ONLINE.value,
            "fps": 30,
            "resolution": "1920x1080",
            "ai_enabled": True,
            "tags": ["cuttack", "transit-hub", DEMO_TAG.lower()],
            "demo_tag": DEMO_TAG,
            "last_heartbeat": now,
            "created_at": now,
            "updated_at": now,
        },
        {
            "camera_id": "CAM-PURI-001",
            "name": "Puri Grand Road Corridor",
            "location": GeoJSONPoint.from_lat_lon(19.8048, 85.8179).model_dump(),
            "junction_name": "Grand Road",
            "corridor": "NH-316 Bhubaneswar-Puri",
            "city": "Puri",
            "district": "Puri",
            "stream_url": "rtsp://demo.odisharoad.local/cam-puri-001",
            "status": CameraStatus.MAINTENANCE.value,
            "fps": 25,
            "resolution": "1280x720",
            "ai_enabled": True,
            "tags": ["puri", "pilgrim-corridor", DEMO_TAG.lower()],
            "demo_tag": DEMO_TAG,
            "last_heartbeat": now - timedelta(hours=2),
            "created_at": now,
            "updated_at": now,
        },
        {
            "camera_id": "CAM-RKL-001",
            "name": "Rourkela Ring Road Sector-2",
            "location": GeoJSONPoint.from_lat_lon(22.2604, 84.8536).model_dump(),
            "junction_name": "Sector-2 Chowk",
            "corridor": "Rourkela Ring Road",
            "city": "Rourkela",
            "district": "Sundargarh",
            "stream_url": "rtsp://demo.odisharoad.local/cam-rkl-001",
            "status": CameraStatus.ONLINE.value,
            "fps": 30,
            "resolution": "1920x1080",
            "ai_enabled": True,
            "tags": ["rourkela", "industrial", DEMO_TAG.lower()],
            "demo_tag": DEMO_TAG,
            "last_heartbeat": now,
            "created_at": now,
            "updated_at": now,
        },
    ]
    for cam in demo_cameras:
        res = db["cameras"].update_one(
            {"camera_id": cam["camera_id"]},
            {"$setOnInsert": cam},
            upsert=True,
        )
        if res.upserted_id is not None:
            counts["cameras"] += 1

    if db["vehicle_detections"].count_documents({"demo_tag": DEMO_TAG}) == 0:
        demo_detections = [
            {
                "detection_id": "DET-DEMO-001",
                "camera_id": "CAM-BBSR-001",
                "junction_name": "Jayadev Vihar",
                "corridor": "NH-16 Bhubaneswar-Cuttack",
                "vehicle_type": "car",
                "count": 48,
                "confidence": 0.94,
                "speed_kmh": 38.5,
                "category_counts": {
                    "cars": 48,
                    "two_wheelers": 65,
                    "buses": 6,
                    "trucks": 8,
                    "autos": 18,
                    "emergency_vehicles": 1,
                    "total": 146,
                },
                "detected_at": now - timedelta(minutes=15),
                "timestamp": now - timedelta(minutes=15),
                "demo_tag": DEMO_TAG,
                "created_at": now,
                "updated_at": now,
            },
            {
                "detection_id": "DET-DEMO-002",
                "camera_id": "CAM-BBSR-002",
                "junction_name": "Rasulgarh Square",
                "corridor": "NH-16 Bhubaneswar-Cuttack",
                "vehicle_type": "two_wheeler",
                "count": 82,
                "confidence": 0.91,
                "speed_kmh": 24.0,
                "category_counts": {
                    "cars": 42,
                    "two_wheelers": 82,
                    "buses": 9,
                    "trucks": 12,
                    "autos": 24,
                    "emergency_vehicles": 0,
                    "total": 169,
                },
                "detected_at": now - timedelta(minutes=10),
                "timestamp": now - timedelta(minutes=10),
                "demo_tag": DEMO_TAG,
                "created_at": now,
                "updated_at": now,
            },
            {
                "detection_id": "DET-DEMO-003",
                "camera_id": "CAM-CTC-001",
                "junction_name": "Badambadi",
                "corridor": "NH-16 Bhubaneswar-Cuttack",
                "vehicle_type": "bus",
                "count": 14,
                "confidence": 0.93,
                "speed_kmh": 31.2,
                "category_counts": {
                    "cars": 35,
                    "two_wheelers": 54,
                    "buses": 14,
                    "trucks": 7,
                    "autos": 21,
                    "emergency_vehicles": 0,
                    "total": 131,
                },
                "detected_at": now - timedelta(minutes=5),
                "timestamp": now - timedelta(minutes=5),
                "demo_tag": DEMO_TAG,
                "created_at": now,
                "updated_at": now,
            },
        ]
        db["vehicle_detections"].insert_many(demo_detections)
        counts["vehicle_detections"] = len(demo_detections)

    if db["traffic_logs"].count_documents({"demo_tag": DEMO_TAG}) == 0:
        demo_traffic_logs = [
            {
                "record_id": "TRF-DEMO-001",
                "camera_id": "CAM-BBSR-001",
                "junction_id": "Jayadev Vihar",
                "junction_name": "Jayadev Vihar",
                "corridor": "NH-16 Bhubaneswar-Cuttack",
                "vehicle_counts": {
                    "cars": 48,
                    "two_wheelers": 65,
                    "buses": 6,
                    "trucks": 8,
                    "autos": 18,
                    "emergency_vehicles": 1,
                    "total": 146,
                },
                "vehicle_count": 146,
                "road_occupancy": 58.5,
                "occupancy_percent": 58.5,
                "avg_speed_kmh": 38.5,
                "average_speed_kmh": 38.5,
                "congestion_level": CongestionLevel.MEDIUM.value,
                "recorded_at": now - timedelta(minutes=12),
                "timestamp": now - timedelta(minutes=12),
                "demo_tag": DEMO_TAG,
                "created_at": now,
                "updated_at": now,
            },
            {
                "record_id": "TRF-DEMO-002",
                "camera_id": "CAM-BBSR-002",
                "junction_id": "Rasulgarh Square",
                "junction_name": "Rasulgarh Square",
                "corridor": "NH-16 Bhubaneswar-Cuttack",
                "vehicle_counts": {
                    "cars": 42,
                    "two_wheelers": 82,
                    "buses": 9,
                    "trucks": 12,
                    "autos": 24,
                    "emergency_vehicles": 0,
                    "total": 169,
                },
                "vehicle_count": 169,
                "road_occupancy": 79.0,
                "occupancy_percent": 79.0,
                "avg_speed_kmh": 24.0,
                "average_speed_kmh": 24.0,
                "congestion_level": CongestionLevel.HIGH.value,
                "recorded_at": now - timedelta(minutes=8),
                "timestamp": now - timedelta(minutes=8),
                "demo_tag": DEMO_TAG,
                "created_at": now,
                "updated_at": now,
            },
            {
                "record_id": "TRF-DEMO-003",
                "camera_id": "CAM-BBSR-003",
                "junction_id": "Master Canteen",
                "junction_name": "Master Canteen",
                "corridor": "Janpath Arterial",
                "vehicle_counts": {
                    "cars": 32,
                    "two_wheelers": 42,
                    "buses": 4,
                    "trucks": 2,
                    "autos": 12,
                    "emergency_vehicles": 0,
                    "total": 92,
                },
                "vehicle_count": 92,
                "road_occupancy": 34.0,
                "occupancy_percent": 34.0,
                "avg_speed_kmh": 46.0,
                "average_speed_kmh": 46.0,
                "congestion_level": CongestionLevel.LOW.value,
                "recorded_at": now - timedelta(minutes=4),
                "timestamp": now - timedelta(minutes=4),
                "demo_tag": DEMO_TAG,
                "created_at": now,
                "updated_at": now,
            },
        ]
        db["traffic_logs"].insert_many(demo_traffic_logs)
        counts["traffic_logs"] = len(demo_traffic_logs)

    if db["traffic_records"].count_documents({"demo_tag": DEMO_TAG}) == 0:
        demo_traffic_records = [
            {
                "record_id": "TRF-DEMO-001",
                "camera_id": "CAM-BBSR-001",
                "junction_id": "Jayadev Vihar",
                "junction_name": "Jayadev Vihar",
                "corridor": "NH-16 Bhubaneswar-Cuttack",
                "vehicle_count": 146,
                "average_speed_kmh": 38.5,
                "occupancy_percent": 58.5,
                "congestion_level": CongestionLevel.MEDIUM.value,
                "recorded_at": now - timedelta(minutes=12),
                "timestamp": now - timedelta(minutes=12),
                "demo_tag": DEMO_TAG,
            },
            {
                "record_id": "TRF-DEMO-002",
                "camera_id": "CAM-BBSR-002",
                "junction_id": "Rasulgarh Square",
                "junction_name": "Rasulgarh Square",
                "corridor": "NH-16 Bhubaneswar-Cuttack",
                "vehicle_count": 169,
                "average_speed_kmh": 24.0,
                "occupancy_percent": 79.0,
                "congestion_level": CongestionLevel.HIGH.value,
                "recorded_at": now - timedelta(minutes=8),
                "timestamp": now - timedelta(minutes=8),
                "demo_tag": DEMO_TAG,
            },
            {
                "record_id": "TRF-DEMO-003",
                "camera_id": "CAM-BBSR-003",
                "junction_id": "Master Canteen",
                "junction_name": "Master Canteen",
                "corridor": "Janpath Arterial",
                "vehicle_count": 92,
                "average_speed_kmh": 46.0,
                "occupancy_percent": 34.0,
                "congestion_level": CongestionLevel.LOW.value,
                "recorded_at": now - timedelta(minutes=4),
                "timestamp": now - timedelta(minutes=4),
                "demo_tag": DEMO_TAG,
            },
        ]
        db["traffic_records"].insert_many(demo_traffic_records)
        counts["traffic_records"] = len(demo_traffic_records)

    if db["traffic_predictions"].count_documents({"demo_tag": DEMO_TAG}) == 0:
        demo_predictions = [
            {
                "prediction_id": "PRD-DEMO-001",
                "camera_id": "CAM-BBSR-002",
                "junction_id": "Rasulgarh Square",
                "junction_name": "Rasulgarh Square",
                "corridor": "NH-16 Bhubaneswar-Cuttack",
                "horizon_minutes": 30,
                "prediction_horizon": "30m",
                "current_congestion_level": "HIGH",
                "predicted_congestion": CongestionLevel.HIGH.value,
                "predicted_congestion_level": "HIGH",
                "predicted_occupancy": 82.0,
                "predicted_speed_kmh": 21.5,
                "predicted_volume": 195,
                "confidence": 0.88,
                "model_confidence": 0.88,
                "model_version": "rule_based_baseline",
                "model_type": "rule_based_baseline",
                "is_demo": True,
                "is_calibrated": False,
                "factors": ["Evening peak commuter surge", "Heavy freight merge on NH-16"],
                "analysis": {"factors": ["Evening peak commuter surge", "Heavy freight merge on NH-16"]},
                "target_time": now + timedelta(minutes=30),
                "timestamp": now,
                "created_at": now,
                "updated_at": now,
                "demo_tag": DEMO_TAG,
            },
            {
                "prediction_id": "PRD-DEMO-002",
                "camera_id": "CAM-BBSR-001",
                "junction_id": "Jayadev Vihar",
                "junction_name": "Jayadev Vihar",
                "corridor": "NH-16 Bhubaneswar-Cuttack",
                "horizon_minutes": 30,
                "prediction_horizon": "30m",
                "current_congestion_level": "MEDIUM",
                "predicted_congestion": CongestionLevel.MEDIUM.value,
                "predicted_congestion_level": "MEDIUM",
                "predicted_occupancy": 61.0,
                "predicted_speed_kmh": 35.0,
                "predicted_volume": 152,
                "confidence": 0.84,
                "model_confidence": 0.84,
                "model_version": "rule_based_baseline",
                "model_type": "rule_based_baseline",
                "is_demo": True,
                "is_calibrated": False,
                "factors": ["Steady arterial flow", "Signal cycle synchronization"],
                "analysis": {"factors": ["Steady arterial flow", "Signal cycle synchronization"]},
                "target_time": now + timedelta(minutes=30),
                "timestamp": now,
                "created_at": now,
                "updated_at": now,
                "demo_tag": DEMO_TAG,
            },
        ]
        db["traffic_predictions"].insert_many(demo_predictions)
        counts["traffic_predictions"] = len(demo_predictions)

    if db["routes"].count_documents({"demo_tag": DEMO_TAG}) == 0:
        demo_route = {
            "route_id": "RT-DEMO-01",
            "route_plan_id": "PLAN-DEMO-001",
            "origin": "Jayadev Vihar, Bhubaneswar",
            "destination": "Badambadi, Cuttack",
            "corridor": "NH-16 Bhubaneswar-Cuttack",
            "origin_location": GeoJSONPoint.from_lat_lon(20.2995, 85.8245).model_dump(),
            "destination_location": GeoJSONPoint.from_lat_lon(20.4625, 85.8830).model_dump(),
            "distance_km": 24.6,
            "estimated_duration_min": 32.0,
            "congestion_score": 1.0,
            "avoided_incidents": [],
            "recommended_route": {
                "route_id": "RT-DEMO-01",
                "name": "Smart Bypass via NH-16 Outer",
                "waypoints": ["Jayadev Vihar", "Pahala", "Phulnakhara", "Badambadi"],
                "distance_km": 24.6,
                "estimated_time_minutes": 32.0,
                "congestion_level": CongestionLevel.LOW.value,
                "is_recommended": True,
                "delay_minutes": 1.0,
            },
            "alternatives": [
                {
                    "route_id": "RT-DEMO-02",
                    "name": "Rasulgarh Direct NH-16",
                    "waypoints": ["Jayadev Vihar", "Rasulgarh Square", "Badambadi"],
                    "distance_km": 22.8,
                    "estimated_time_minutes": 44.5,
                    "congestion_level": CongestionLevel.HIGH.value,
                    "is_recommended": False,
                    "delay_minutes": 12.5,
                }
            ],
            "created_at": now,
            "updated_at": now,
            "demo_tag": DEMO_TAG,
        }
        db["routes"].insert_one(demo_route)
        counts["routes"] = 1

    demo_notifications: list[dict[str, Any]] = [
        {
            "notification_id": "NTF-DEMO-001",
            "recipient_id": "operator",
            "recipient_role": UserRole.OPERATOR.value,
            "camera_id": "CAM-BBSR-002",
            "title": "High Congestion Alert: Rasulgarh Square",
            "message": "Road occupancy at Rasulgarh Square (CAM-BBSR-002) reached 79.0% (DEMO).",
            "severity": "warning",
            "channel": "in_app",
            "is_read": False,
            "read_at": None,
            "metadata": {"corridor": "NH-16 Bhubaneswar-Cuttack", "demo_tag": DEMO_TAG},
            "demo_tag": DEMO_TAG,
            "created_at": now - timedelta(minutes=6),
            "updated_at": now - timedelta(minutes=6),
        },
        {
            "notification_id": "NTF-DEMO-002",
            "recipient_id": "admin",
            "recipient_role": UserRole.ADMIN.value,
            "camera_id": "CAM-PURI-001",
            "title": "Camera Maintenance Notice: Puri Grand Road",
            "message": "CAM-PURI-001 is in maintenance mode with stale heartbeat (DEMO).",
            "severity": "info",
            "channel": "in_app",
            "is_read": False,
            "read_at": None,
            "metadata": {"corridor": "NH-316 Bhubaneswar-Puri", "demo_tag": DEMO_TAG},
            "demo_tag": DEMO_TAG,
            "created_at": now - timedelta(minutes=3),
            "updated_at": now - timedelta(minutes=3),
        },
    ]
    for notif in demo_notifications:
        res = db["notifications"].update_one(
            {"notification_id": notif["notification_id"]},
            {"$setOnInsert": notif},
            upsert=True,
        )
        if res.upserted_id is not None:
            counts["notifications"] += 1

    demo_audit_logs: list[dict[str, Any]] = [
        {
            "audit_id": "AUD-DEMO-001",
            "actor_id": "system",
            "actor_username": "system",
            "actor_role": UserRole.ADMIN.value,
            "action": "database.seed_demo",
            "resource_type": "system",
            "resource_id": "demo_seed",
            "status": "success",
            "details": {"demo_tag": DEMO_TAG, "note": "Initial idempotent demo seed"},
            "ip_address": None,
            "demo_tag": DEMO_TAG,
            "created_at": now,
            "updated_at": now,
        }
    ]
    for entry in demo_audit_logs:
        res = db["audit_logs"].update_one(
            {"audit_id": entry["audit_id"]},
            {"$setOnInsert": entry},
            upsert=True,
        )
        if res.upserted_id is not None:
            counts["audit_logs"] += 1

    logger.info("DEMO seed completed (no fake accidents seeded): %s", counts)
    return counts


if __name__ == "__main__":
    import json
    from app.database.mongodb import get_database

    database = get_database()
    result = seed_demo_data(database)
    print(json.dumps({"status": "ok", "inserted": result}, indent=2))
