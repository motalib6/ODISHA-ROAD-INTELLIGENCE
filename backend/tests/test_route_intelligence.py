"""Tests for the Smart Route Intelligence backend (OSRM + congestion overlay + history)."""

from typing import Any

from fastapi.testclient import TestClient
import httpx
import pytest
from pymongo.database import Database

from app.services import route_service


def _mock_osrm_two_routes() -> list[dict[str, Any]]:
    """Return two OSRM-shaped GeoJSON routes between Bhubaneswar and Cuttack."""
    return [
        {
            "distance": 12500.0,  # 12.5 km (passes directly through 20.3500, 85.8200)
            "duration": 900.0,    # 15 min
            "geometry": {
                "type": "LineString",
                "coordinates": [
                    [85.8200, 20.2950],
                    [85.8200, 20.3500],
                    [85.8200, 20.3900],
                    [85.8400, 20.4200],
                ],
            },
            "legs": [{"summary": "NH-16 Primary Corridor"}],
        },
        {
            "distance": 14200.0,  # 14.2 km (eastern bypass far from 20.3500, 85.8200)
            "duration": 1020.0,   # 17 min
            "geometry": {
                "type": "LineString",
                "coordinates": [
                    [85.8200, 20.2950],
                    [85.9500, 20.3400],
                    [85.9600, 20.3800],
                    [85.8400, 20.4200],
                ],
            },
            "legs": [{"summary": "Nandankanan Bypass"}],
        },
    ]


def test_smart_route_plan_recommends_lower_congestion_with_traffic_module(
    client: TestClient,
    mock_db: Database,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """When traffic_records + cameras show congestion on Route 1, Route 2 is recommended with traffic_module source."""
    mock_db["cameras"].insert_many(
        [
            {
                "camera_id": "CAM-CONGESTED-01",
                "name": "Congested Node",
                "location": {"latitude": 20.3500, "longitude": 85.8200},
                "status": "online",
            },
            {
                "camera_id": "CAM-CLEAR-02",
                "name": "Clear Bypass Node",
                "location": {"latitude": 20.3600, "longitude": 85.9550},
                "status": "online",
            },
        ]
    )
    mock_db["traffic_records"].delete_many({})
    mock_db["traffic_records"].insert_many(
        [
            {
                "camera_id": "CAM-CONGESTED-01",
                "junction_name": "Rasulgarh Chok",
                "corridor": "NH-16",
                "congestion_level": "high",
                "occupancy_percent": 88.0,
                "vehicle_count": 95,
                "recorded_at": "2026-12-02T09:00:00Z",
            },
            {
                "camera_id": "CAM-CLEAR-02",
                "junction_name": "Nandankanan Bypass",
                "corridor": "NH-16",
                "congestion_level": "low",
                "occupancy_percent": 15.0,
                "vehicle_count": 10,
                "recorded_at": "2026-12-02T09:01:00Z",
            },
        ]
    )

    async def _fake_fetch(*_args: Any, **_kwargs: Any) -> list[dict[str, Any]]:
        return _mock_osrm_two_routes()

    monkeypatch.setattr(route_service, "_fetch_osrm_routes", _fake_fetch)

    resp = client.post(
        "/api/v1/routes/intelligence/plan",
        json={
            "origin_lat": 20.2950,
            "origin_lng": 85.8200,
            "destination_lat": 20.3200,
            "destination_lng": 85.8400,
            "origin_label": "Jayadev Vihar",
            "destination_label": "Cuttack Link Road",
            "corridor": "NH-16",
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()

    assert body["routing_provider"] == "OSRM (OpenStreetMap)"
    assert "road routing only" in body["osrm_notice"].lower()
    assert "not live traffic" in body["osrm_notice"].lower()
    assert body["is_demo_congestion"] is False
    assert body["demo_tag"] is None

    rec = body["recommended_route"]
    assert rec["is_recommended"] is True
    assert rec["congestion_source"] == "traffic_module"
    assert rec["route_id"].startswith("OSRM-2-")
    assert rec["distance_km"] > 0
    assert rec["estimated_duration_minutes"] > 0
    assert rec["congestion_level"] in {"LOW", "MEDIUM", "HIGH"}
    assert isinstance(rec["congested_segments_count"], int)
    assert rec["recommendation_reason"]
    assert rec["geometry"]["type"] == "LineString"

    assert len(body["alternatives"]) == 1
    alt = body["alternatives"][0]
    assert alt["route_id"].startswith("OSRM-1-")
    assert alt["congested_segments_count"] >= 1
    assert alt["congestion_level"] == "HIGH"

    # Verify persistence in route_search_history & GET /history
    hist_doc = mock_db["route_search_history"].find_one({"search_id": body["search_id"]})
    assert hist_doc is not None

    hist_resp = client.get("/api/v1/routes/intelligence/history")
    assert hist_resp.status_code == 200
    assert any(item["search_id"] == body["search_id"] for item in hist_resp.json())


def test_smart_route_plan_marks_demo_when_traffic_records_empty(
    client: TestClient,
    mock_db: Database,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """When traffic_records is empty, simulated congestion is clearly marked as DEMO."""
    mock_db["traffic_records"].delete_many({})

    async def _fake_fetch(*_args: Any, **_kwargs: Any) -> list[dict[str, Any]]:
        return _mock_osrm_two_routes()

    monkeypatch.setattr(route_service, "_fetch_osrm_routes", _fake_fetch)

    resp = client.post(
        "/api/v1/routes/intelligence/plan",
        json={
            "origin_lat": 20.2950,
            "origin_lng": 85.8200,
            "destination_lat": 20.3200,
            "destination_lng": 85.8400,
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["is_demo_congestion"] is True
    assert body["demo_tag"] == "DEMO"
    assert body["recommended_route"]["is_demo_congestion"] is True
    assert body["recommended_route"]["demo_tag"] == "DEMO"
    assert body["recommended_route"]["congestion_source"] == "simulated_demo"


def test_smart_route_validation_and_osrm_error_handling(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Invalid coordinates return 422; OSRM timeout/failure returns 504/502."""
    bad_coords = client.post(
        "/api/v1/routes/intelligence/plan",
        json={
            "origin_lat": 120.0,
            "origin_lng": 85.82,
            "destination_lat": 20.32,
            "destination_lng": 85.84,
        },
    )
    assert bad_coords.status_code == 422

    class _TimeoutClient:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            pass

        async def __aenter__(self) -> "_TimeoutClient":
            return self

        async def __aexit__(self, *args: Any) -> None:
            return None

        async def get(self, *args: Any, **kwargs: Any) -> Any:
            raise httpx.TimeoutException("timed out")

    monkeypatch.setattr(route_service.httpx, "AsyncClient", _TimeoutClient)
    timeout_resp = client.post(
        "/api/v1/routes/intelligence/plan",
        json={
            "origin_lat": 20.2950,
            "origin_lng": 85.8200,
            "destination_lat": 20.3200,
            "destination_lng": 85.8400,
        },
    )
    assert timeout_resp.status_code == 504
    assert timeout_resp.json()["error_code"] == "OSRM_TIMEOUT"


def test_legacy_route_endpoints_remain_backwards_compatible(
    client: TestClient,
    operator_headers: dict[str, str],
) -> None:
    """Existing POST /api/v1/routes/plan and GET /api/v1/routes still work."""
    plan_resp = client.post(
        "/api/v1/routes/plan",
        json={
            "origin": "Jayadev Vihar",
            "destination": "Master Canteen",
            "corridor": "NH-16 Bhubaneswar-Cuttack",
        },
        headers=operator_headers,
    )
    assert plan_resp.status_code == 201
    assert plan_resp.json()["origin"] == "Jayadev Vihar"

    list_resp = client.get("/api/v1/routes", headers=operator_headers)
    assert list_resp.status_code == 200
    assert len(list_resp.json()) >= 1
