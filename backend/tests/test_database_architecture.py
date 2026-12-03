"""Comprehensive tests for MongoDB architecture, schemas, repositories, seeding, health, and RBAC."""

from datetime import datetime, timedelta, timezone
from typing import Any

import mongomock
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from pymongo.database import Database
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError

from app.core.exceptions import AppException, ConflictException, DatabaseUnavailableException
from app.core.security import verify_password
from app.database import mongodb
from app.database.init_db import init_database
from app.database.mongodb import ensure_indexes, get_db, redact_mongodb_uri
from app.database.schemas import (
    COLLECTION_VALIDATORS,
    GEOJSON_POINT_SCHEMA,
    TARGET_COLLECTIONS,
    get_all_validators,
    get_validator,
)
from app.database.seed import seed_demo_data
from app.main import app
from app.models.domain import IncidentStatus
from app.repositories import (
    AccidentIncidentRepository,
    AuditLogRepository,
    CameraRepository,
    EmergencyEventRepository,
    NotificationRepository,
    RouteRepository,
    TrafficLogRepository,
    TrafficPredictionRepository,
    UserRepository,
    VehicleDetectionRepository,
)
from app.schemas.common import GeoJSONPoint


def _index_keys(collection: Any) -> list[tuple[list[tuple[str, Any]], dict[str, Any]]]:
    """Return normalized (key_items, index_info) pairs for all indexes on a collection."""
    info = collection.index_information()
    return [(list(meta["key"]), meta) for meta in info.values()]


def _has_index(
    collection: Any,
    expected_keys: list[tuple[str, Any]],
    *,
    unique: bool | None = None,
) -> bool:
    """Check whether a collection has an index matching `expected_keys` and optional `unique` flag."""
    for keys, meta in _index_keys(collection):
        if keys == expected_keys:
            if unique is None or bool(meta.get("unique", False)) == unique:
                return True
    return False


# ---------------------------------------------------------------------------
# 1. init_database() non-destructive & idempotent initialization
# ---------------------------------------------------------------------------


def test_init_database_creates_all_collections_and_is_idempotent() -> None:
    """init_database(db) creates all 10 target collections, preserves data, and is idempotent."""
    client = mongomock.MongoClient()
    try:
        db = client["test_init_db"]
        # Pre-populate a document in one of the collections to verify non-destructiveness.
        db["cameras"].insert_one({"camera_id": "CAM-EXISTING-01", "name": "Existing Camera"})

        first = init_database(db)
        assert first["collections_total"] == 10
        assert first["indexes_ensured"] is True
        existing_names = set(db.list_collection_names())
        for name in TARGET_COLLECTIONS:
            assert name in existing_names, f"Missing target collection: {name}"

        # Existing document must remain untouched.
        preserved = db["cameras"].find_one({"camera_id": "CAM-EXISTING-01"})
        assert preserved is not None
        assert preserved["name"] == "Existing Camera"

        # Second run must be idempotent and create zero new collections.
        second = init_database(db)
        assert second["collections_created"] == []
        assert second["indexes_ensured"] is True
        assert db["cameras"].count_documents({"camera_id": "CAM-EXISTING-01"}) == 1
    finally:
        client.close()


# ---------------------------------------------------------------------------
# 2. Index verification across all 10 collections
# ---------------------------------------------------------------------------


def test_all_expected_indexes_exist_on_all_10_collections() -> None:
    """ensure_indexes(db) creates all required unique, compound, sparse, and 2dsphere indexes."""
    client = mongomock.MongoClient()
    try:
        db = client["test_indexes_db"]
        ensure_indexes(db)

        # 1. users
        assert _has_index(db["users"], [("username", 1)], unique=True)
        assert _has_index(db["users"], [("email", 1)], unique=True)
        assert _has_index(db["users"], [("role", 1)])

        # 2. cameras
        assert _has_index(db["cameras"], [("camera_id", 1)], unique=True)
        assert _has_index(db["cameras"], [("location", "2dsphere")])
        assert _has_index(db["cameras"], [("status", 1)])
        assert _has_index(db["cameras"], [("corridor", 1)])

        # 3. vehicle_detections
        assert _has_index(db["vehicle_detections"], [("camera_id", 1), ("timestamp", -1)])
        assert _has_index(db["vehicle_detections"], [("vehicle_type", 1)])
        assert _has_index(db["vehicle_detections"], [("track_id", 1)])

        # 4. traffic_logs
        assert _has_index(db["traffic_logs"], [("camera_id", 1), ("recorded_at", -1)])
        assert _has_index(db["traffic_logs"], [("congestion_level", 1)])
        assert _has_index(db["traffic_logs"], [("junction_name", 1)])

        # 5. traffic_predictions
        assert _has_index(db["traffic_predictions"], [("camera_id", 1), ("target_time", -1)])
        assert _has_index(db["traffic_predictions"], [("junction_id", 1), ("target_time", -1)])

        # 6. accident_incidents
        assert _has_index(db["accident_incidents"], [("incident_id", 1)], unique=True)
        assert _has_index(db["accident_incidents"], [("location", "2dsphere")])
        assert _has_index(
            db["accident_incidents"],
            [("verification_status", 1), ("detection_timestamp", -1)],
        )
        assert _has_index(
            db["accident_incidents"],
            [("camera_id", 1), ("incident_type", 1), ("detection_timestamp", -1)],
        )
        assert _has_index(db["accident_incidents"], [("dedup_key", 1)], unique=True)

        # 7. routes
        assert _has_index(
            db["routes"],
            [("origin", 1), ("destination", 1), ("created_at", -1)],
        )
        assert _has_index(db["routes"], [("origin_location", "2dsphere")])
        assert _has_index(db["routes"], [("destination_location", "2dsphere")])

        # 8. emergency_events
        assert _has_index(db["emergency_events"], [("event_id", 1)], unique=True)
        assert _has_index(db["emergency_events"], [("incident_id", 1), ("created_at", -1)])
        assert _has_index(db["emergency_events"], [("response_status", 1)])
        assert _has_index(db["emergency_events"], [("notification_status", 1)])

        # 9. notifications
        assert _has_index(
            db["notifications"],
            [("recipient_id", 1), ("is_read", 1), ("created_at", -1)],
        )
        assert _has_index(db["notifications"], [("incident_id", 1)])
        assert _has_index(db["notifications"], [("severity", 1)])

        # 10. audit_logs
        assert _has_index(db["audit_logs"], [("actor_id", 1), ("created_at", -1)])
        assert _has_index(db["audit_logs"], [("resource_type", 1), ("resource_id", 1)])
        assert _has_index(db["audit_logs"], [("action", 1)])
    finally:
        client.close()


# ---------------------------------------------------------------------------
# 3. BSON $jsonSchema definitions for all 10 collections
# ---------------------------------------------------------------------------


def test_bson_json_schema_definitions_exist_for_all_10_collections() -> None:
    """COLLECTION_VALIDATORS defines valid $jsonSchema rules for every target collection."""
    assert len(TARGET_COLLECTIONS) == 10
    assert set(COLLECTION_VALIDATORS.keys()) == set(TARGET_COLLECTIONS)
    assert GEOJSON_POINT_SCHEMA["bsonType"] == "object"
    assert GEOJSON_POINT_SCHEMA["required"] == ["type", "coordinates"]

    all_validators = get_all_validators()
    assert set(all_validators.keys()) == set(TARGET_COLLECTIONS)

    for name in TARGET_COLLECTIONS:
        validator = get_validator(name)
        assert validator is not None, f"Missing validator for {name}"
        assert "$jsonSchema" in validator
        schema = validator["$jsonSchema"]
        assert schema["bsonType"] == "object"
        assert isinstance(schema["required"], list) and len(schema["required"]) > 0
        assert isinstance(schema["properties"], dict)

    assert get_validator("nonexistent_collection") is None


# ---------------------------------------------------------------------------
# 4. GeoJSONPoint validation
# ---------------------------------------------------------------------------


def test_geojson_point_validation() -> None:
    """GeoJSONPoint accepts valid [lon, lat] and rejects out-of-range or malformed coordinates."""
    pt = GeoJSONPoint(coordinates=[85.8245, 20.2961])
    assert pt.type == "Point"
    assert pt.longitude == pytest.approx(85.8245)
    assert pt.latitude == pytest.approx(20.2961)

    pt_from_lat_lon = GeoJSONPoint.from_lat_lon(latitude=20.4625, longitude=85.8830)
    assert pt_from_lat_lon.coordinates == [85.8830, 20.4625]

    # Boundary values are valid
    GeoJSONPoint(coordinates=[-180.0, -90.0])
    GeoJSONPoint(coordinates=[180.0, 90.0])

    # Out-of-range longitude
    with pytest.raises(ValidationError):
        GeoJSONPoint(coordinates=[180.01, 20.0])
    with pytest.raises(ValidationError):
        GeoJSONPoint(coordinates=[-180.01, 20.0])

    # Out-of-range latitude
    with pytest.raises(ValidationError):
        GeoJSONPoint(coordinates=[85.8, 90.01])
    with pytest.raises(ValidationError):
        GeoJSONPoint(coordinates=[85.8, -90.01])

    # Wrong coordinate count or wrong geometry type
    with pytest.raises(ValidationError):
        GeoJSONPoint(coordinates=[85.8])
    with pytest.raises(ValidationError):
        GeoJSONPoint(type="Polygon", coordinates=[85.8, 20.3])  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# 5. CRUD & specialized methods for all 10 repositories
# ---------------------------------------------------------------------------


def test_user_repository_crud_and_uniqueness() -> None:
    """UserRepository supports create, lookup by username/email, listing, and duplicate rejection."""
    client = mongomock.MongoClient()
    try:
        db = client["test_repos_users"]
        ensure_indexes(db)
        repo = UserRepository(db)

        created = repo.create_user(
            {
                "username": "odisha_op",
                "email": "op@odisharoad.demo",
                "hashed_password": "$2b$12$hashedvalue",
                "role": "operator",
                "is_active": True,
            }
        )
        assert created["username"] == "odisha_op"
        assert "created_at" in created
        assert repo.find_by_username("odisha_op") is not None
        assert repo.find_by_email("op@odisharoad.demo") is not None
        assert repo.find_by_username_or_email("op@odisharoad.demo") is not None
        assert len(repo.list_users(role="operator", is_active=True)) == 1

        with pytest.raises(ConflictException):
            repo.create_user(
                {
                    "username": "odisha_op2",
                    "email": "op@odisharoad.demo",
                    "hashed_password": "$2b$12$hashedvalue",
                    "role": "operator",
                    "is_active": True,
                }
            )
    finally:
        client.close()


def test_camera_repository_crud_and_find_near(monkeypatch: pytest.MonkeyPatch) -> None:
    """CameraRepository supports CRUD, unique camera_id, and geospatial find_near queries."""
    client = mongomock.MongoClient()
    try:
        db = client["test_repos_cameras"]
        ensure_indexes(db)
        repo = CameraRepository(db)

        cam = repo.insert_one(
            {
                "camera_id": "CAM-TST-01",
                "name": "Master Canteen Square",
                "location": GeoJSONPoint.from_lat_lon(20.2686, 85.8431).model_dump(),
                "corridor": "Janpath",
                "status": "online",
                "ai_enabled": True,
            }
        )
        assert cam["camera_id"] == "CAM-TST-01"
        assert repo.find_by_camera_id("CAM-TST-01") is not None
        assert len(repo.list_cameras(status="online", corridor="Janpath")) == 1

        updated = repo.update_by_camera_id("CAM-TST-01", {"status": "maintenance"})
        assert updated is not None
        assert updated["status"] == "maintenance"

        # Verify duplicate camera_id raises ConflictException
        with pytest.raises(ConflictException):
            repo.insert_one(
                {
                    "camera_id": "CAM-TST-01",
                    "name": "Duplicate",
                    "location": GeoJSONPoint.from_lat_lon(20.2686, 85.8431).model_dump(),
                    "corridor": "Janpath",
                    "status": "online",
                }
            )

        # Verify find_near builds a proper 2dsphere $near query and returns matching cameras
        captured_queries: list[dict[str, Any]] = []
        orig_find_many = repo.find_many

        def _spy_find_many(query: dict[str, Any] | None = None, **kwargs: Any) -> list[dict[str, Any]]:
            captured_queries.append(query or {})
            try:
                return orig_find_many(query, **kwargs)
            except Exception:
                # mongomock may not implement $near in all versions; fallback after verifying query shape
                return orig_find_many({}, **kwargs)

        monkeypatch.setattr(repo, "find_many", _spy_find_many)
        near_results = repo.find_near(lon=85.8431, lat=20.2686, max_distance_m=2000.0, limit=5)
        assert len(captured_queries) == 1
        near_clause = captured_queries[0]["location"]["$near"]
        assert near_clause["$geometry"] == {"type": "Point", "coordinates": [85.8431, 20.2686]}
        assert near_clause["$maxDistance"] == 2000.0
        assert len(near_results) == 1
    finally:
        client.close()


def test_vehicle_traffic_and_prediction_repositories() -> None:
    """VehicleDetectionRepository, TrafficLogRepository, and TrafficPredictionRepository work end-to-end."""
    client = mongomock.MongoClient()
    try:
        db = client["test_repos_telemetry"]
        ensure_indexes(db)

        veh_repo = VehicleDetectionRepository(db)
        det = veh_repo.record_detection(
            {"camera_id": "CAM-BBSR-001", "vehicle_type": "car", "confidence": 0.94, "speed_kmh": 42.5}
        )
        assert det["vehicle_type"] == "car"
        assert len(veh_repo.list_by_camera("CAM-BBSR-001")) == 1
        assert len(veh_repo.list_recent()) == 1

        traffic_repo = TrafficLogRepository(db)
        log = traffic_repo.record_log(
            {
                "camera_id": "CAM-BBSR-001",
                "junction_name": "Jayadev Vihar",
                "vehicle_counts": {"car": 18, "bike": 24},
                "road_occupancy": 64.0,
                "congestion_level": "medium",
            }
        )
        assert log["congestion_level"] == "medium"
        assert len(traffic_repo.list_by_camera("CAM-BBSR-001")) == 1
        assert len(traffic_repo.list_by_junction("Jayadev Vihar")) == 1
        assert len(traffic_repo.list_recent(congestion_level="medium")) == 1

        pred_repo = TrafficPredictionRepository(db)
        pred = pred_repo.record_prediction(
            {
                "camera_id": "CAM-BBSR-001",
                "junction_id": "JNC-JV-01",
                "target_time": datetime.now(timezone.utc) + timedelta(minutes=15),
                "predicted_congestion": "high",
                "confidence": 0.88,
            }
        )
        assert pred["predicted_congestion"] == "high"
        assert len(pred_repo.list_by_junction("JNC-JV-01")) == 1
        assert len(pred_repo.list_recent()) == 1
    finally:
        client.close()


def test_accident_incident_repository_crud_and_duplicate_prevention() -> None:
    """AccidentIncidentRepository prevents duplicate incidents in window and supports verification."""
    client = mongomock.MongoClient()
    try:
        db = client["test_repos_accidents"]
        ensure_indexes(db)
        repo = AccidentIncidentRepository(db)
        now = datetime.now(timezone.utc)
        loc = GeoJSONPoint.from_lat_lon(20.2995, 85.8245).model_dump()

        inc = repo.create_incident(
            {
                "incident_id": "INC-TEST-001",
                "camera_id": "CAM-BBSR-001",
                "location": loc,
                "incident_type": "collision",
                "confidence_score": 0.91,
                "detection_timestamp": now,
            },
            dedup_window_seconds=300,
        )
        assert inc["incident_id"] == "INC-TEST-001"
        assert inc["verification_status"] == IncidentStatus.PENDING.value
        assert repo.find_by_incident_id("INC-TEST-001") is not None

        # Duplicate within 300s window must raise ConflictException by default
        with pytest.raises(ConflictException):
            repo.create_incident(
                {
                    "camera_id": "CAM-BBSR-001",
                    "location": loc,
                    "incident_type": "collision",
                    "confidence_score": 0.89,
                    "detection_timestamp": now + timedelta(seconds=30),
                },
                dedup_window_seconds=300,
                raise_on_duplicate=True,
            )

        # With raise_on_duplicate=False, returns the existing incident
        returned = repo.create_incident(
            {
                "camera_id": "CAM-BBSR-001",
                "location": loc,
                "incident_type": "collision",
                "confidence_score": 0.89,
                "detection_timestamp": now + timedelta(seconds=30),
            },
            dedup_window_seconds=300,
            raise_on_duplicate=False,
        )
        assert returned["incident_id"] == "INC-TEST-001"

        # Verification update
        verified = repo.update_verification(
            "INC-TEST-001",
            IncidentStatus.VERIFIED,
            verified_by="admin",
        )
        assert verified is not None
        assert verified["verification_status"] == IncidentStatus.VERIFIED.value
        assert verified["verified_by"] == "admin"
    finally:
        client.close()


def test_route_emergency_notification_and_audit_repositories() -> None:
    """RouteRepository, EmergencyEventRepository, NotificationRepository, and immutable AuditLogRepository."""
    client = mongomock.MongoClient()
    try:
        db = client["test_repos_ops"]
        ensure_indexes(db)

        # RouteRepository
        route_repo = RouteRepository(db)
        route = route_repo.save_route(
            {
                "origin": "Jayadev Vihar",
                "destination": "Cuttack Badambadi",
                "distance_km": 24.5,
                "estimated_duration_min": 38.0,
            }
        )
        assert route["origin"] == "Jayadev Vihar"
        assert len(route_repo.list_recent(origin="Jayadev Vihar")) == 1

        # EmergencyEventRepository
        emerg_repo = EmergencyEventRepository(db)
        ev = emerg_repo.create_event({"incident_id": "INC-TEST-001"})
        assert ev["simulated"] is True
        assert ev["response_status"] == "prepared"
        updated_ev = emerg_repo.update_status(
            "INC-TEST-001",
            notification_status="sent",
            response_status="acknowledged",
            acknowledged_at=datetime.now(timezone.utc),
        )
        assert updated_ev is not None
        assert updated_ev["response_status"] == "acknowledged"
        assert len(emerg_repo.list_events(response_status="acknowledged")) == 1

        # NotificationRepository
        notif_repo = NotificationRepository(db)
        notif = notif_repo.create_notification(
            {
                "recipient_id": "admin",
                "title": "High Congestion Alert",
                "message": "Rasulgarh Square occupancy > 85%",
                "severity": "warning",
            }
        )
        assert notif["is_read"] is False
        assert len(notif_repo.list_unread(recipient_id="admin")) == 1
        read_notif = notif_repo.mark_as_read(notif["notification_id"])
        assert read_notif is not None
        assert read_notif["is_read"] is True
        assert len(notif_repo.list_unread(recipient_id="admin")) == 0

        # AuditLogRepository (append-only / immutable)
        audit_repo = AuditLogRepository(db)
        entry = audit_repo.log_action(
            action="camera.update",
            resource_type="camera",
            resource_id="CAM-BBSR-001",
            actor_id="admin",
            actor_username="admin",
            actor_role="admin",
            details={"status": "maintenance"},
        )
        assert entry["action"] == "camera.update"
        assert len(audit_repo.list_by_actor("admin")) == 1
        assert len(audit_repo.list_by_resource("camera", "CAM-BBSR-001")) == 1

        with pytest.raises(AppException) as exc_info:
            audit_repo.update_one({"audit_id": entry["audit_id"]}, {"action": "tampered"})
        assert exc_info.value.status_code == 405
        assert exc_info.value.error_code == "AUDIT_LOG_IMMUTABLE"
    finally:
        client.close()


# ---------------------------------------------------------------------------
# 6. seed_demo_data(db) idempotency, security, and no fake incidents
# ---------------------------------------------------------------------------


def test_seed_demo_data_idempotent_non_destructive_and_safe() -> None:
    """seed_demo_data(db) is idempotent, hashes all passwords, and never seeds fake accidents."""
    client = mongomock.MongoClient()
    try:
        db = client["test_seed_db"]
        ensure_indexes(db)

        # Insert an existing custom user to ensure seed_demo_data does not wipe it
        db["users"].insert_one(
            {
                "username": "custom_keep",
                "email": "custom@odisharoad.demo",
                "hashed_password": "$2b$12$keepexistinghash",
                "role": "operator",
                "is_active": True,
                "created_at": datetime.now(timezone.utc),
            }
        )

        first_counts = seed_demo_data(db)
        assert first_counts["users"] >= 2
        assert first_counts["cameras"] >= 1

        # Existing user preserved
        assert db["users"].find_one({"username": "custom_keep"}) is not None

        # Passwords are hashed, never plain-text
        admin_doc = db["users"].find_one({"username": "admin"})
        assert admin_doc is not None
        assert "password" not in admin_doc
        assert admin_doc["hashed_password"] != "admin123"
        assert verify_password("admin123", admin_doc["hashed_password"])

        # No fake accidents or emergencies
        assert db["accident_incidents"].count_documents({}) == 0
        assert db["accidents"].count_documents({}) == 0
        assert db["emergency_events"].count_documents({}) == 0
        assert db["emergency_records"].count_documents({}) == 0

        # Idempotent second run
        second_counts = seed_demo_data(db)
        assert second_counts["users"] == 0
        assert second_counts["cameras"] == 0
    finally:
        client.close()


# ---------------------------------------------------------------------------
# 7. /api/v1/health connected & degraded states, no secret leakage
# ---------------------------------------------------------------------------


def test_health_endpoint_connected_and_degraded_no_secret_leakage(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Health endpoint reports connected/degraded states cleanly without leaking credentials."""
    # Connected state (using conftest's mock_db)
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"
    assert "collections" in body
    assert body["collections"]["total"] == 10

    # Degraded state when ping_database fails
    from app.api.v1 import health as health_module

    monkeypatch.setattr(health_module, "ping_database", lambda _db: (False, None))
    degraded = client.get("/api/v1/health")
    assert degraded.status_code == 200
    degraded_body = degraded.json()
    assert degraded_body["status"] == "degraded"
    assert degraded_body["database"] == "disconnected"
    assert degraded_body["collections"]["ready"] == 0
    assert "mongodb://" not in degraded.text
    assert "mongodb+srv://" not in degraded.text

    # Verify URI redaction helper strips credentials
    redacted = redact_mongodb_uri("mongodb+srv://admin:supersecret@cluster0.example.mongodb.net/db")
    assert "supersecret" not in redacted
    assert "admin" not in redacted


# ---------------------------------------------------------------------------
# 8. Connection failure error handling (DatabaseUnavailableException -> 503)
# ---------------------------------------------------------------------------


def test_database_unavailable_returns_503(monkeypatch: pytest.MonkeyPatch) -> None:
    """DatabaseUnavailableException and PyMongo connection errors map to HTTP 503."""

    def _failing_get_db() -> Any:
        raise DatabaseUnavailableException("Simulated MongoDB outage")

    app.dependency_overrides[get_db] = _failing_get_db
    try:
        with TestClient(app, raise_server_exceptions=False) as test_client:
            resp = test_client.get("/api/v1/health")
            assert resp.status_code == 503
            data = resp.json()
            assert data["error_code"] == "DATABASE_UNAVAILABLE"
    finally:
        app.dependency_overrides.clear()

    # Also verify global ConnectionFailure / ServerSelectionTimeoutError handler
    mock_client = mongomock.MongoClient()
    mock_db_instance = mock_client["test_503"]

    def _ok_db() -> Any:
        yield mock_db_instance

    app.dependency_overrides[get_db] = _ok_db
    try:
        from app.api.v1 import health as health_module

        def _raise_conn_failure(_db: Database) -> tuple[bool, float | None]:
            raise ServerSelectionTimeoutError("Timed out")

        monkeypatch.setattr(health_module, "ping_database", _raise_conn_failure)
        with TestClient(app, raise_server_exceptions=False) as test_client:
            resp = test_client.get("/api/v1/health")
            assert resp.status_code == 503
            assert resp.json()["error_code"] == "DATABASE_UNAVAILABLE"
    finally:
        app.dependency_overrides.clear()
        mock_client.close()


# ---------------------------------------------------------------------------
# 9. /api/v1/notifications & /api/v1/audit-logs RBAC
# ---------------------------------------------------------------------------


def test_notifications_and_audit_logs_rbac(
    client: TestClient,
    mock_db: Database,
    admin_headers: dict[str, str],
    operator_headers: dict[str, str],
) -> None:
    """Notifications allow operator/admin; audit-logs are restricted to admin (operator gets 403)."""
    # Seed a notification and an audit log so endpoints return concrete records
    notif_repo = NotificationRepository(mock_db)
    notif = notif_repo.create_notification(
        {
            "recipient_id": "operator",
            "title": "Test Notification",
            "message": "Check camera feed",
            "severity": "info",
        }
    )
    audit_repo = AuditLogRepository(mock_db)
    audit_repo.log_action(
        action="system.check",
        resource_type="system",
        resource_id="health",
        actor_id="admin",
        actor_username="admin",
        actor_role="admin",
    )

    # Unauthenticated requests must be rejected with 401
    assert client.get("/api/v1/notifications").status_code == 401
    assert client.get("/api/v1/audit-logs").status_code == 401

    # Operator can read and mark notifications as read
    op_notifs = client.get("/api/v1/notifications", headers=operator_headers)
    assert op_notifs.status_code == 200
    patch_resp = client.patch(
        f"/api/v1/notifications/{notif['notification_id']}/read",
        headers=operator_headers,
    )
    assert patch_resp.status_code == 200

    # Admin can read notifications and audit logs
    assert client.get("/api/v1/notifications", headers=admin_headers).status_code == 200
    admin_audit = client.get("/api/v1/audit-logs", headers=admin_headers)
    assert admin_audit.status_code == 200

    # Operator is forbidden (403) from reading audit logs
    op_audit = client.get("/api/v1/audit-logs", headers=operator_headers)
    assert op_audit.status_code == 403


# ---------------------------------------------------------------------------
# 10. verify_atlas.py non-destructive Atlas verification
# ---------------------------------------------------------------------------


def test_verify_atlas_non_destructive_and_redacts_credentials(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """verify_atlas.main() verifies all 10 collections, indexes, CRUD, and cleans up safely."""
    import json
    import sys

    from app.database import verify_atlas as verify_atlas_mod

    mock_client = mongomock.MongoClient()
    try:
        db = mock_client["odisha_atlas_verify_test"]
        # Pre-populate an existing document to ensure verify_atlas never touches it.
        db["cameras"].insert_one(
            {
                "camera_id": "CAM-PROD-KEEP-01",
                "name": "Existing Production Camera",
                "location": {"type": "Point", "coordinates": [85.82, 20.29]},
                "corridor": "NH-16",
                "status": "online",
                "created_at": datetime.now(timezone.utc),
            }
        )

        secret_uri = "mongodb+srv://atlas_user:super_secret_pass_99@cluster0.example.mongodb.net/db"
        monkeypatch.setattr(verify_atlas_mod.settings, "MONGODB_URI", secret_uri)
        monkeypatch.setattr(verify_atlas_mod, "get_database", lambda: db)
        monkeypatch.setattr(verify_atlas_mod, "close_client", lambda: None)
        monkeypatch.setattr(sys, "argv", ["verify_atlas"])

        exit_code = verify_atlas_mod.main()
        assert exit_code == 0

        captured = capsys.readouterr()
        assert "super_secret_pass_99" not in captured.out
        assert "atlas_user" not in captured.out
        assert "mongodb+srv://***:***@" in captured.out

        report = json.loads(captured.out)
        assert report["status"] == "passed"
        assert report["connection"]["connected"] is True
        assert report["schema_verification"]["all_collections_present"] is True
        assert report["schema_verification"]["all_indexes_verified"] is True
        assert report["crud_verification"]["all_crud_passed"] is True
        assert report["crud_verification"]["emergency_simulation"]["simulated_flag"] is True

        # Pre-existing production document must remain untouched, and no ATLAS-VERIFY-* docs left behind.
        assert db["cameras"].count_documents({}) == 1
        assert db["cameras"].find_one({"camera_id": "CAM-PROD-KEEP-01"}) is not None
        assert db["traffic_logs"].count_documents({}) == 0
        assert db["vehicle_detections"].count_documents({}) == 0
        assert db["accident_incidents"].count_documents({}) == 0
        assert db["emergency_events"].count_documents({}) == 0
    finally:
        mock_client.close()
