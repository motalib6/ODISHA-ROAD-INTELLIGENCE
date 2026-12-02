"""Tests for accident verification workflow, route planning, simulated 108/112 emergency handoff, and analytics."""

from fastapi.testclient import TestClient


def test_accident_candidate_source_validation_and_verify_reject(
    client: TestClient,
    operator_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    """Only ai_engine or is_test_event=True candidates are accepted; verify/reject record history."""
    invalid_payload = {
        "camera_id": "CAM-BBSR-001",
        "source": "manual_guess",
        "is_test_event": False,
        "confidence": 0.91,
        "video_evidence_ref": "s3://evidence/clip-invalid.mp4",
        "gps_location": {"latitude": 20.2995, "longitude": 85.8245, "address": "Jayadev Vihar"},
    }
    bad_resp = client.post("/api/v1/accidents", json=invalid_payload, headers=operator_headers)
    assert bad_resp.status_code == 422

    # Zero fake accidents seeded by default
    initial_list = client.get("/api/v1/accidents", headers=operator_headers)
    assert initial_list.status_code == 200
    assert initial_list.json() == []

    ai_payload = {
        "camera_id": "CAM-BBSR-001",
        "source": "ai_engine",
        "is_test_event": False,
        "confidence": 0.93,
        "video_evidence_ref": "s3://odisha-evidence/cam-bbsr-001-clip01.mp4",
        "gps_location": {"latitude": 20.2995, "longitude": 85.8245, "address": "Jayadev Vihar NH-16"},
        "junction_name": "Jayadev Vihar",
        "severity": "high",
        "description": "Two-vehicle collision detected by vision model",
    }
    create_resp = client.post("/api/v1/accidents", json=ai_payload, headers=operator_headers)
    assert create_resp.status_code == 201
    inc = create_resp.json()
    inc_id = inc["id"]
    assert inc["status"] == "pending"
    assert inc["verification_history"] == []

    verify_resp = client.post(
        f"/api/v1/accidents/{inc_id}/verify",
        json={"notes": "Confirmed collision on CCTV feed"},
        headers=operator_headers,
    )
    assert verify_resp.status_code == 200
    verified = verify_resp.json()
    assert verified["status"] == "verified"
    assert len(verified["verification_history"]) == 1
    assert verified["verification_history"][0]["action"] == "verified"
    assert verified["verification_history"][0]["actor_username"] == "operator"

    # Test explicit test event + reject workflow
    test_event_payload = {
        "camera_id": "CAM-BBSR-002",
        "source": "qa_harness",
        "is_test_event": True,
        "confidence": 0.72,
        "video_evidence_ref": "s3://odisha-evidence/test-false-positive.mp4",
        "gps_location": {"latitude": 20.2902, "longitude": 85.8624, "address": "Rasulgarh Square"},
        "junction_name": "Rasulgarh Square",
        "severity": "medium",
    }
    test_create = client.post("/api/v1/accidents", json=test_event_payload, headers=admin_headers)
    assert test_create.status_code == 201
    test_inc_id = test_create.json()["id"]

    reject_resp = client.post(
        f"/api/v1/accidents/{test_inc_id}/reject",
        json={"notes": "False positive shadow artifact", "reason": "false_positive"},
        headers=admin_headers,
    )
    assert reject_resp.status_code == 200
    rejected = reject_resp.json()
    assert rejected["status"] == "rejected"
    assert len(rejected["verification_history"]) == 1
    assert rejected["verification_history"][0]["action"] == "rejected"
    assert rejected["verification_history"][0]["actor_username"] == "admin"


def test_route_planning_and_list(
    client: TestClient,
    operator_headers: dict[str, str],
) -> None:
    """Route planner computes recommended route and alternatives and lists saved routes."""
    plan_resp = client.post(
        "/api/v1/routes/plan",
        json={
            "origin": "Jayadev Vihar",
            "destination": "Cuttack Badambadi",
            "corridor": "NH-16 Bhubaneswar-Cuttack",
            "avoid_congestion": True,
            "vehicle_type": "ambulance",
        },
        headers=operator_headers,
    )
    assert plan_resp.status_code == 201
    data = plan_resp.json()
    assert data["origin"] == "Jayadev Vihar"
    assert data["destination"] == "Cuttack Badambadi"
    assert data["recommended_route"]["is_recommended"] is True
    assert data["recommended_route"]["distance_km"] > 0

    list_resp = client.get("/api/v1/routes", headers=operator_headers)
    assert list_resp.status_code == 200
    assert len(list_resp.json()) >= 1


def test_simulated_emergency_108_112_handoff_and_analytics(
    client: TestClient,
    operator_headers: dict[str, str],
) -> None:
    """Emergency handoff requires verified incident, is marked simulated=True, and analytics reflect data."""
    # Create and verify an accident candidate
    create_resp = client.post(
        "/api/v1/accidents",
        json={
            "camera_id": "CAM-BBSR-001",
            "source": "ai_engine",
            "is_test_event": False,
            "confidence": 0.96,
            "video_evidence_ref": "s3://odisha-evidence/cam-bbsr-001-handoff.mp4",
            "gps_location": {"latitude": 20.2995, "longitude": 85.8245},
            "junction_name": "Jayadev Vihar",
            "severity": "critical",
        },
        headers=operator_headers,
    )
    assert create_resp.status_code == 201
    inc_id = create_resp.json()["id"]

    # Preparing before verification should fail
    unverified_prep = client.post(
        "/api/v1/emergency/prepare",
        json={"incident_id": inc_id, "service_type": "108/112", "priority": "critical"},
        headers=operator_headers,
    )
    assert unverified_prep.status_code == 400

    # Verify incident
    verify_resp = client.post(
        f"/api/v1/accidents/{inc_id}/verify",
        json={"notes": "Verified for 108/112 simulated dispatch"},
        headers=operator_headers,
    )
    assert verify_resp.status_code == 200

    # Prepare simulated emergency handoff
    prep_resp = client.post(
        "/api/v1/emergency/prepare",
        json={
            "incident_id": inc_id,
            "service_type": "108/112",
            "priority": "critical",
            "notes": "Prepare simulated ambulance + police handoff",
        },
        headers=operator_headers,
    )
    assert prep_resp.status_code == 201
    em_record = prep_resp.json()
    em_id = em_record["id"]
    assert em_record["simulated"] is True
    assert "SIMULATED" in em_record["simulation_notice"].upper()
    assert em_record["status"] == "prepared"

    # Dispatch simulated handoff
    dispatch_resp = client.post(
        "/api/v1/emergency/dispatch",
        json={
            "emergency_id": em_id,
            "service_code": "108/112",
            "unit_assigned": "AMB-108-BBSR-04",
            "notes": "Simulated dispatch triggered",
        },
        headers=operator_headers,
    )
    assert dispatch_resp.status_code == 200
    assert dispatch_resp.json()["simulated"] is True
    assert dispatch_resp.json()["status"] == "dispatched_simulated"

    # Update status
    patch_resp = client.patch(
        f"/api/v1/emergency/{em_id}/status",
        json={"status": "resolved", "notes": "Simulated desk resolved incident"},
        headers=operator_headers,
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["status"] == "resolved"

    queue_resp = client.get("/api/v1/emergency/queue", headers=operator_headers)
    assert queue_resp.status_code == 200
    assert any(item["id"] == em_id for item in queue_resp.json())

    # Analytics endpoints
    overview = client.get("/api/v1/analytics", headers=operator_headers)
    assert overview.status_code == 200

    daily = client.get("/api/v1/analytics/daily", headers=operator_headers)
    assert daily.status_code == 200
    assert "total_vehicles" in daily.json()

    weekly = client.get("/api/v1/analytics/weekly", headers=operator_headers)
    assert weekly.status_code == 200
    assert "daily_stats" in weekly.json()

    incidents = client.get("/api/v1/analytics/incidents", headers=operator_headers)
    assert incidents.status_code == 200
    assert incidents.json()["total_incidents"] >= 1
    assert incidents.json()["verified_count"] >= 1

    cameras = client.get("/api/v1/analytics/cameras", headers=operator_headers)
    assert cameras.status_code == 200
    assert cameras.json()["total_cameras"] >= 1
