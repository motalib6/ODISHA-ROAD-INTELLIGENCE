"""Tests for cameras, vehicle detections/occupancy, and traffic classification/predictions."""

from fastapi.testclient import TestClient


def test_camera_crud_and_status(
    client: TestClient,
    admin_headers: dict[str, str],
    operator_headers: dict[str, str],
) -> None:
    """Admin can register/update cameras; operator gets 403 on register but can update status."""
    list_resp = client.get("/api/v1/cameras")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) >= 1

    new_cam = {
        "camera_id": "CAM-PURI-099",
        "name": "Puri Grand Road AI Node",
        "location": {
            "latitude": 19.8135,
            "longitude": 85.8312,
            "junction_name": "Medical Square",
            "corridor": "NH-316 Bhubaneswar-Puri",
            "city": "Puri",
            "district": "Puri",
        },
        "stream_url": "rtsp://demo.odisharoad.local/cam-puri-099",
        "status": "online",
        "fps": 30,
        "resolution": "1920x1080",
        "ai_enabled": True,
        "tags": ["nh316", "test"],
    }

    op_create = client.post("/api/v1/cameras", json=new_cam, headers=operator_headers)
    assert op_create.status_code == 403

    create_resp = client.post("/api/v1/cameras", json=new_cam, headers=admin_headers)
    assert create_resp.status_code == 201
    assert create_resp.json()["camera_id"] == "CAM-PURI-099"

    get_resp = client.get("/api/v1/cameras/CAM-PURI-099")
    assert get_resp.status_code == 200
    assert get_resp.json()["location"]["city"] == "Puri"

    update_resp = client.put(
        "/api/v1/cameras/CAM-PURI-099",
        json={"fps": 60, "name": "Puri Grand Road AI Node v2"},
        headers=admin_headers,
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["fps"] == 60

    status_resp = client.patch(
        "/api/v1/cameras/CAM-PURI-099/status",
        json={"status": "maintenance", "reason": "Lens calibration"},
        headers=operator_headers,
    )
    assert status_resp.status_code == 200
    assert status_resp.json()["status"] == "maintenance"


def test_vehicle_detections_counts_and_occupancy(
    client: TestClient,
    operator_headers: dict[str, str],
) -> None:
    """Vehicle detection ingestion, category counts, camera stats, and occupancy endpoints work."""
    det_payload = {
        "camera_id": "CAM-BBSR-001",
        "junction_name": "Jayadev Vihar",
        "corridor": "NH-16 Bhubaneswar-Cuttack",
        "vehicle_type": "car",
        "count": 14,
        "confidence": 0.94,
        "speed_kmh": 42.5,
    }
    create_det = client.post(
        "/api/v1/vehicles/detections",
        json=det_payload,
        headers=operator_headers,
    )
    assert create_det.status_code == 201
    assert create_det.json()["vehicle_type"] == "car"

    list_det = client.get("/api/v1/vehicles/detections?camera_id=CAM-BBSR-001")
    assert list_det.status_code == 200
    assert len(list_det.json()) >= 1

    counts_resp = client.get("/api/v1/vehicles/counts")
    assert counts_resp.status_code == 200
    counts = counts_resp.json()
    assert counts["total"] >= 14
    assert counts["cars"] >= 14

    cam_stats = client.get("/api/v1/vehicles/cameras/CAM-BBSR-001/stats")
    assert cam_stats.status_code == 200
    assert cam_stats.json()["camera_id"] == "CAM-BBSR-001"
    assert cam_stats.json()["total_vehicles"] >= 14

    occ_payload = {
        "camera_id": "CAM-BBSR-001",
        "junction_name": "Jayadev Vihar",
        "lane_id": "L1-NORTH",
        "occupancy_percent": 68.5,
        "queue_length_m": 120.0,
    }
    create_occ = client.post(
        "/api/v1/vehicles/occupancy",
        json=occ_payload,
        headers=operator_headers,
    )
    assert create_occ.status_code == 201
    assert create_occ.json()["occupancy_percent"] == 68.5

    list_occ = client.get("/api/v1/vehicles/occupancy?camera_id=CAM-BBSR-001")
    assert list_occ.status_code == 200
    assert len(list_occ.json()) >= 1


def test_traffic_classification_and_predictions(
    client: TestClient,
    operator_headers: dict[str, str],
) -> None:
    """Traffic records auto-classify Low/Medium/High congestion and predictions persist."""
    high_payload = {
        "camera_id": "CAM-BBSR-001",
        "junction_name": "Jayadev Vihar",
        "corridor": "NH-16 Bhubaneswar-Cuttack",
        "vehicle_count": 95,
        "average_speed_kmh": 14.0,
        "occupancy_percent": 85.0,
    }
    high_resp = client.post(
        "/api/v1/traffic/records",
        json=high_payload,
        headers=operator_headers,
    )
    assert high_resp.status_code == 201
    assert high_resp.json()["congestion_level"] == "high"

    low_payload = {
        "camera_id": "CAM-BBSR-002",
        "junction_name": "Rasulgarh Square",
        "corridor": "NH-16 Bhubaneswar-Cuttack",
        "vehicle_count": 12,
        "average_speed_kmh": 54.0,
        "occupancy_percent": 18.0,
    }
    low_resp = client.post(
        "/api/v1/traffic/records",
        json=low_payload,
        headers=operator_headers,
    )
    assert low_resp.status_code == 201
    assert low_resp.json()["congestion_level"] == "low"

    live_resp = client.get("/api/v1/traffic/live?congestion_level=high")
    assert live_resp.status_code == 200
    assert any(item["congestion_level"] == "high" for item in live_resp.json())

    junctions_resp = client.get("/api/v1/traffic/junctions")
    assert junctions_resp.status_code == 200
    assert len(junctions_resp.json()) >= 1

    pred_payload = {
        "junction_name": "Jayadev Vihar",
        "corridor": "NH-16 Bhubaneswar-Cuttack",
        "horizon_minutes": 30,
        "predicted_congestion": "high",
        "predicted_speed_kmh": 18.5,
        "predicted_volume": 110,
        "confidence": 0.89,
        "factors": ["evening_peak", "school_zone"],
    }
    pred_create = client.post(
        "/api/v1/traffic/predictions",
        json=pred_payload,
        headers=operator_headers,
    )
    assert pred_create.status_code == 201
    assert pred_create.json()["predicted_congestion"] == "high"

    pred_list = client.get("/api/v1/traffic/predictions?junction_name=Jayadev%20Vihar")
    assert pred_list.status_code == 200
    assert len(pred_list.json()) >= 1
