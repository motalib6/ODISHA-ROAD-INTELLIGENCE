"""Idempotent DEMO seed data for Odisha Road Intelligence (no fake accidents)."""

from datetime import datetime, timedelta, timezone
from typing import Any

from pymongo.database import Database

from app.core.logging import get_logger
from app.core.security import hash_password
from app.models.domain import CameraStatus, CongestionLevel, DEMO_TAG, UserRole

logger = get_logger(__name__)


def seed_demo_data(db: Database) -> dict[str, int]:
    """Seed clearly labeled DEMO users, Odisha cameras, vehicle/traffic/prediction/route records.

    NOTE: Never seeds fake accident detections or fake emergency records.
    """
    now = datetime.now(timezone.utc)
    counts: dict[str, int] = {
        "users": 0,
        "cameras": 0,
        "vehicle_detections": 0,
        "traffic_occupancy": 0,
        "traffic_records": 0,
        "prediction_records": 0,
        "routes": 0,
    }

    demo_users: list[dict[str, Any]] = [
        {
            "username": "admin",
            "full_name": "Rajesh S. (DEMO Admin)",
            "email": "admin@odisharoad.demo",
            "hashed_password": hash_password("admin123"),
            "role": UserRole.ADMIN.value,
            "is_active": True,
            "demo_tag": DEMO_TAG,
            "created_at": now,
        },
        {
            "username": "operator",
            "full_name": "Ananya M. (DEMO Operator)",
            "email": "operator@odisharoad.demo",
            "hashed_password": hash_password("operator123"),
            "role": UserRole.OPERATOR.value,
            "is_active": True,
            "demo_tag": DEMO_TAG,
            "created_at": now,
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
            "location": {
                "latitude": 20.2995,
                "longitude": 85.8245,
                "junction_name": "Jayadev Vihar",
                "corridor": "NH-16 Bhubaneswar-Cuttack",
                "city": "Bhubaneswar",
                "district": "Khordha",
            },
            "corridor": "NH-16 Bhubaneswar-Cuttack",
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
            "location": {
                "latitude": 20.2902,
                "longitude": 85.8624,
                "junction_name": "Rasulgarh Square",
                "corridor": "NH-16 Bhubaneswar-Cuttack",
                "city": "Bhubaneswar",
                "district": "Khordha",
            },
            "corridor": "NH-16 Bhubaneswar-Cuttack",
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
            "location": {
                "latitude": 20.2689,
                "longitude": 85.8436,
                "junction_name": "Master Canteen",
                "corridor": "Janpath Arterial",
                "city": "Bhubaneswar",
                "district": "Khordha",
            },
            "corridor": "Janpath Arterial",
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
            "location": {
                "latitude": 20.4625,
                "longitude": 85.8830,
                "junction_name": "Badambadi",
                "corridor": "NH-16 Bhubaneswar-Cuttack",
                "city": "Cuttack",
                "district": "Cuttack",
            },
            "corridor": "NH-16 Bhubaneswar-Cuttack",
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
            "location": {
                "latitude": 19.8048,
                "longitude": 85.8179,
                "junction_name": "Grand Road",
                "corridor": "NH-316 Bhubaneswar-Puri",
                "city": "Puri",
                "district": "Puri",
            },
            "corridor": "NH-316 Bhubaneswar-Puri",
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
            "location": {
                "latitude": 22.2604,
                "longitude": 84.8536,
                "junction_name": "Sector-2 Chowk",
                "corridor": "Rourkela Ring Road",
                "city": "Rourkela",
                "district": "Sundargarh",
            },
            "corridor": "Rourkela Ring Road",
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
            },
        ]
        db["vehicle_detections"].insert_many(demo_detections)
        counts["vehicle_detections"] = len(demo_detections)

    if db["traffic_occupancy"].count_documents({"demo_tag": DEMO_TAG}) == 0:
        demo_occupancy = [
            {
                "occupancy_id": "OCC-DEMO-001",
                "camera_id": "CAM-BBSR-001",
                "junction_name": "Jayadev Vihar",
                "lane_id": "L1-NORTH",
                "occupancy_percent": 58.5,
                "queue_length_m": 42.0,
                "recorded_at": now - timedelta(minutes=10),
                "timestamp": now - timedelta(minutes=10),
                "demo_tag": DEMO_TAG,
            },
            {
                "occupancy_id": "OCC-DEMO-002",
                "camera_id": "CAM-BBSR-002",
                "junction_name": "Rasulgarh Square",
                "lane_id": "L2-EAST",
                "occupancy_percent": 79.0,
                "queue_length_m": 85.0,
                "recorded_at": now - timedelta(minutes=5),
                "timestamp": now - timedelta(minutes=5),
                "demo_tag": DEMO_TAG,
            },
        ]
        db["traffic_occupancy"].insert_many(demo_occupancy)
        counts["traffic_occupancy"] = len(demo_occupancy)

    if db["traffic_records"].count_documents({"demo_tag": DEMO_TAG}) == 0:
        demo_traffic = [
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
        db["traffic_records"].insert_many(demo_traffic)
        counts["traffic_records"] = len(demo_traffic)

    if db["prediction_records"].count_documents({"demo_tag": DEMO_TAG}) == 0:
        demo_predictions = [
            {
                "prediction_id": "PRD-DEMO-001",
                "junction_id": "Rasulgarh Square",
                "junction_name": "Rasulgarh Square",
                "corridor": "NH-16 Bhubaneswar-Cuttack",
                "horizon_minutes": 30,
                "predicted_congestion": CongestionLevel.HIGH.value,
                "predicted_speed_kmh": 21.5,
                "predicted_volume": 195,
                "confidence": 0.88,
                "factors": ["Evening peak commuter surge", "Heavy freight merge on NH-16"],
                "target_time": now + timedelta(minutes=30),
                "created_at": now,
                "demo_tag": DEMO_TAG,
            },
            {
                "prediction_id": "PRD-DEMO-002",
                "junction_id": "Jayadev Vihar",
                "junction_name": "Jayadev Vihar",
                "corridor": "NH-16 Bhubaneswar-Cuttack",
                "horizon_minutes": 30,
                "predicted_congestion": CongestionLevel.MEDIUM.value,
                "predicted_speed_kmh": 35.0,
                "predicted_volume": 152,
                "confidence": 0.84,
                "factors": ["Steady arterial flow", "Signal cycle synchronization"],
                "target_time": now + timedelta(minutes=30),
                "created_at": now,
                "demo_tag": DEMO_TAG,
            },
        ]
        db["prediction_records"].insert_many(demo_predictions)
        counts["prediction_records"] = len(demo_predictions)

    if db["routes"].count_documents({"demo_tag": DEMO_TAG}) == 0:
        demo_route = {
            "route_plan_id": "PLAN-DEMO-001",
            "origin": "Jayadev Vihar, Bhubaneswar",
            "destination": "Badambadi, Cuttack",
            "corridor": "NH-16 Bhubaneswar-Cuttack",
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
            "demo_tag": DEMO_TAG,
        }
        db["routes"].insert_one(demo_route)
        counts["routes"] = 1

    logger.info("DEMO seed completed (no fake accidents seeded): %s", counts)
    return counts
