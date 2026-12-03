"""Non-destructive live MongoDB Atlas verification script and CLI entrypoint.

Usage (from ``backend/`` or repo root):
    python -m app.database.verify_atlas
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
import sys
from typing import Any
from uuid import uuid4

from pymongo.database import Database

from app.core.config import _BACKEND_ENV_FILE, settings
from app.core.logging import setup_logging
from app.database.init_db import init_database
from app.database.mongodb import close_client, get_database, ping_database, redact_mongodb_uri
from app.database.schemas import TARGET_COLLECTIONS
from app.models.domain import IncidentStatus
from app.repositories import (
    AccidentIncidentRepository,
    CameraRepository,
    EmergencyEventRepository,
    TrafficLogRepository,
    VehicleDetectionRepository,
)
from app.services import analytics_service

# Expected indexes per target collection matching ensure_indexes() in mongodb.py.
# Format: (key_spec, expected_unique_or_None)
EXPECTED_INDEXES: dict[str, list[tuple[list[tuple[str, Any]], bool | None]]] = {
    "users": [
        ([("username", 1)], True),
        ([("email", 1)], True),
        ([("role", 1)], False),
    ],
    "cameras": [
        ([("camera_id", 1)], True),
        ([("location", "2dsphere")], False),
        ([("status", 1)], False),
        ([("corridor", 1)], False),
    ],
    "vehicle_detections": [
        ([("camera_id", 1), ("timestamp", -1)], False),
        ([("vehicle_type", 1)], False),
        ([("track_id", 1)], False),
    ],
    "traffic_logs": [
        ([("camera_id", 1), ("recorded_at", -1)], False),
        ([("congestion_level", 1)], False),
        ([("junction_name", 1)], False),
    ],
    "traffic_predictions": [
        ([("camera_id", 1), ("target_time", -1)], False),
        ([("junction_id", 1), ("target_time", -1)], False),
    ],
    "accident_incidents": [
        ([("incident_id", 1)], True),
        ([("location", "2dsphere")], False),
        ([("verification_status", 1), ("detection_timestamp", -1)], False),
        ([("camera_id", 1), ("incident_type", 1), ("detection_timestamp", -1)], False),
        ([("dedup_key", 1)], True),
    ],
    "routes": [
        ([("origin", 1), ("destination", 1), ("created_at", -1)], False),
        ([("origin_location", "2dsphere")], False),
        ([("destination_location", "2dsphere")], False),
    ],
    "emergency_events": [
        ([("event_id", 1)], True),
        ([("incident_id", 1), ("created_at", -1)], False),
        ([("response_status", 1)], False),
        ([("notification_status", 1)], False),
    ],
    "notifications": [
        ([("recipient_id", 1), ("is_read", 1), ("created_at", -1)], False),
        ([("incident_id", 1)], False),
        ([("severity", 1)], False),
    ],
    "audit_logs": [
        ([("actor_id", 1), ("created_at", -1)], False),
        ([("resource_type", 1), ("resource_id", 1)], False),
        ([("action", 1)], False),
    ],
}


def _has_index(
    collection: Any,
    expected_keys: list[tuple[str, Any]],
    unique: bool | None,
) -> bool:
    """Return True if `collection` has an index matching `expected_keys` and `unique`."""
    info = collection.index_information()
    for meta in info.values():
        if list(meta.get("key", [])) == expected_keys:
            if unique is None or bool(meta.get("unique", False)) == unique:
                return True
    return False


def _format_key_spec(keys: list[tuple[str, Any]]) -> str:
    """Format an index key specification for JSON reporting."""
    return ", ".join(f"{field}:{direction}" for field, direction in keys)


def _check_config(uri: str | None = None, db_name: str | None = None) -> dict[str, Any]:
    """Validate configuration without exposing credentials."""
    raw_uri = uri if uri is not None else settings.MONGODB_URI
    target_db = db_name if db_name is not None else settings.MONGODB_DB_NAME
    redacted = redact_mongodb_uri(raw_uri)

    env_exists = _BACKEND_ENV_FILE.exists() or Path(".env").exists()
    is_localhost = "localhost" in raw_uri.lower() or "127.0.0.1" in raw_uri
    warnings: list[str] = []

    if not env_exists:
        warnings.append(
            f"No .env file found at '{_BACKEND_ENV_FILE}' or current working directory; "
            "using environment variables or defaults."
        )
    if is_localhost:
        warnings.append(
            "MONGODB_URI points to localhost/127.0.0.1 rather than a MongoDB Atlas cluster."
        )

    return {
        "mongodb_uri_redacted": redacted,
        "database_name": target_db,
        "env_file_present": env_exists,
        "is_localhost": is_localhost,
        "warnings": warnings,
    }


def _verify_collections_and_indexes(db: Database) -> dict[str, Any]:
    """Verify all 10 target collections and their expected indexes exist."""
    existing_collections = sorted(db.list_collection_names())
    existing_set = set(existing_collections)
    missing_collections = [name for name in TARGET_COLLECTIONS if name not in existing_set]

    index_results: dict[str, Any] = {}
    all_indexes_verified = True
    for col_name in TARGET_COLLECTIONS:
        expected = EXPECTED_INDEXES.get(col_name, [])
        missing_for_col: list[str] = []
        for keys, unique in expected:
            if not _has_index(db[col_name], keys, unique):
                missing_for_col.append(_format_key_spec(keys))
        verified = len(missing_for_col) == 0 and col_name in existing_set
        if not verified:
            all_indexes_verified = False
        index_results[col_name] = {
            "expected_count": len(expected),
            "present_count": len(db[col_name].index_information()),
            "missing": missing_for_col,
            "verified": verified,
        }

    return {
        "target_collections": list(TARGET_COLLECTIONS),
        "existing_collections": existing_collections,
        "missing_collections": missing_collections,
        "all_collections_present": len(missing_collections) == 0,
        "all_indexes_verified": all_indexes_verified,
        "indexes": index_results,
    }


def _run_crud_verification(db: Database) -> dict[str, Any]:
    """Execute isolated Task 3 CRUD verification using `ATLAS-VERIFY-*` IDs and clean up."""
    token = uuid4().hex[:8].upper()
    camera_id = f"ATLAS-VERIFY-CAM-{token}"
    junction_name = f"ATLAS-VERIFY-JUNC-{token}"
    track_id = f"ATLAS-VERIFY-TRK-{token}"
    incident_id = f"ATLAS-VERIFY-INC-{token}"
    event_id = f"ATLAS-VERIFY-EVT-{token}"
    now = datetime.now(timezone.utc)

    camera_repo = CameraRepository(db)
    traffic_repo = TrafficLogRepository(db)
    vehicle_repo = VehicleDetectionRepository(db)
    accident_repo = AccidentIncidentRepository(db)
    emergency_repo = EmergencyEventRepository(db)

    results: dict[str, Any] = {
        "run_token": token,
        "camera_crud": {},
        "traffic_log": {},
        "vehicle_detection": {},
        "accident_incident": {},
        "emergency_simulation": {},
        "analytics": {},
        "cleanup": {},
    }

    try:
        # 1. Camera CRUD: Create -> Read -> Update -> Delete
        created_cam = camera_repo.insert_one(
            {
                "camera_id": camera_id,
                "name": f"Atlas Verify Camera {token}",
                "location": {"type": "Point", "coordinates": [85.8245, 20.2961]},
                "junction_name": junction_name,
                "corridor": "ATLAS-VERIFY-CORRIDOR",
                "status": "online",
                "ai_enabled": True,
            }
        )
        read_cam = camera_repo.find_by_camera_id(camera_id)
        updated_cam = camera_repo.update_by_camera_id(camera_id, {"status": "maintenance"})
        del_res = db["cameras"].delete_one({"camera_id": camera_id})
        after_del = camera_repo.find_by_camera_id(camera_id)

        results["camera_crud"] = {
            "created": created_cam.get("camera_id") == camera_id,
            "read": read_cam is not None and read_cam.get("camera_id") == camera_id,
            "updated": updated_cam is not None and updated_cam.get("status") == "maintenance",
            "deleted": del_res.deleted_count == 1 and after_del is None,
        }

        # 2. Traffic log: Save -> Retrieve history
        saved_log = traffic_repo.record_log(
            {
                "camera_id": camera_id,
                "junction_name": junction_name,
                "vehicle_counts": {"car": 4, "motorcycle": 2, "bus": 1, "truck": 0, "auto": 1},
                "road_occupancy": 32.5,
                "avg_speed_kmh": 41.0,
                "congestion_level": "medium",
                "recorded_at": now,
            }
        )
        history = traffic_repo.list_by_camera(camera_id, limit=10)
        results["traffic_log"] = {
            "saved": saved_log.get("camera_id") == camera_id,
            "retrieved_count": len(history),
            "history_retrieved": any(doc.get("junction_name") == junction_name for doc in history),
        }

        # 3. Vehicle detection summary
        saved_det = vehicle_repo.record_detection(
            {
                "camera_id": camera_id,
                "vehicle_type": "car",
                "track_id": track_id,
                "confidence": 0.92,
                "speed_kmh": 38.5,
                "timestamp": now,
            }
        )
        dets = vehicle_repo.list_by_camera(camera_id, limit=10)
        results["vehicle_detection"] = {
            "saved": saved_det.get("track_id") == track_id,
            "retrieved_count": len(dets),
        }

        # 4. Accident incident: Create TEST_ATLAS_VERIFY -> Update verification status
        created_inc = accident_repo.create_incident(
            {
                "incident_id": incident_id,
                "camera_id": camera_id,
                "location": {"type": "Point", "coordinates": [85.8245, 20.2961]},
                "incident_type": "TEST_ATLAS_VERIFY",
                "severity": "low",
                "confidence_score": 0.85,
                "detection_timestamp": now,
                "verification_status": IncidentStatus.PENDING.value,
                "description": "Isolated Atlas verification test incident",
            },
            raise_on_duplicate=True,
        )
        verified_inc = accident_repo.update_verification(
            incident_id=incident_id,
            verification_status=IncidentStatus.VERIFIED,
            verified_by="ATLAS-VERIFY-SCRIPT",
        )
        results["accident_incident"] = {
            "created": created_inc.get("incident_id") == incident_id
            and created_inc.get("incident_type") == "TEST_ATLAS_VERIFY",
            "verified": verified_inc is not None
            and verified_inc.get("verification_status") == IncidentStatus.VERIFIED.value,
        }

        # 5. Emergency simulation record (simulated: True)
        created_evt = emergency_repo.create_event(
            {
                "event_id": event_id,
                "incident_id": incident_id,
                "notification_status": "pending",
                "response_status": "handoff_simulated",
                "handoff_type": "108/112_simulated",
                "notes": "Isolated Atlas verification simulated event",
            }
        )
        results["emergency_simulation"] = {
            "saved": created_evt.get("incident_id") == incident_id,
            "simulated_flag": created_evt.get("simulated") is True,
        }

        # 6. Analytics retrieval
        overview = analytics_service.get_analytics_overview(db)
        results["analytics"] = {
            "retrieved": isinstance(overview, dict)
            and all(k in overview for k in ("daily", "weekly", "incidents", "cameras")),
            "total_cameras_observed": overview.get("cameras", {}).get("total_cameras"),
            "total_incidents_observed": overview.get("incidents", {}).get("total_incidents"),
        }
    finally:
        # Strictly delete ONLY the temporary ATLAS-VERIFY-* documents created in this run.
        results["cleanup"] = {
            "cameras_deleted": db["cameras"].delete_many({"camera_id": camera_id}).deleted_count,
            "traffic_logs_deleted": db["traffic_logs"]
            .delete_many({"camera_id": camera_id})
            .deleted_count,
            "vehicle_detections_deleted": db["vehicle_detections"]
            .delete_many({"camera_id": camera_id})
            .deleted_count,
            "accident_incidents_deleted": db["accident_incidents"]
            .delete_many({"incident_id": incident_id})
            .deleted_count,
            "emergency_events_deleted": db["emergency_events"]
            .delete_many({"incident_id": incident_id})
            .deleted_count,
        }

    results["all_crud_passed"] = all(
        [
            all(results["camera_crud"].values()),
            results["traffic_log"].get("saved") and results["traffic_log"].get("history_retrieved"),
            results["vehicle_detection"].get("saved")
            and results["vehicle_detection"].get("retrieved_count", 0) >= 1,
            results["accident_incident"].get("created")
            and results["accident_incident"].get("verified"),
            results["emergency_simulation"].get("saved")
            and results["emergency_simulation"].get("simulated_flag"),
            results["analytics"].get("retrieved"),
        ]
    )
    return results


def verify_atlas(
    db: Database | None = None,
    *,
    uri: str | None = None,
    db_name: str | None = None,
) -> dict[str, Any]:
    """Run full non-destructive MongoDB Atlas verification and return a structured report."""
    config_report = _check_config(uri=uri, db_name=db.name if db is not None else db_name)
    database = db if db is not None else get_database()

    connected, latency_ms = ping_database(database)
    report: dict[str, Any] = {
        "status": "failed",
        "config": config_report,
        "connection": {
            "connected": connected,
            "latency_ms": latency_ms,
        },
        "init": None,
        "schema_verification": None,
        "crud_verification": None,
    }

    if not connected:
        return report

    init_summary = init_database(database)
    schema_report = _verify_collections_and_indexes(database)
    crud_report = _run_crud_verification(database)

    report["init"] = init_summary
    report["schema_verification"] = schema_report
    report["crud_verification"] = crud_report

    if (
        schema_report["all_collections_present"]
        and schema_report["all_indexes_verified"]
        and crud_report["all_crud_passed"]
    ):
        report["status"] = "passed"

    return report


def main() -> int:
    """CLI entrypoint for live MongoDB Atlas verification."""
    parser = argparse.ArgumentParser(
        description="Non-destructive live MongoDB Atlas verification for Odisha Road Intelligence."
    )
    parser.parse_args()

    setup_logging()
    for handler in logging.getLogger().handlers:
        if isinstance(handler, logging.StreamHandler):
            handler.setStream(sys.stderr)
    try:
        report = verify_atlas()
        print(json.dumps(report, indent=2, default=str))
        return 0 if report.get("status") == "passed" else 1
    finally:
        close_client()


if __name__ == "__main__":
    raise SystemExit(main())
