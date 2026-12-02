"""Tests for WebSocket connections, ping/pong, channel validation, and event broadcasts."""

from fastapi.testclient import TestClient


def test_websocket_connection_ping_and_broadcast(
    client: TestClient,
    operator_headers: dict[str, str],
) -> None:
    """Connecting to /api/v1/ws/traffic receives handshake, pong, and live traffic broadcasts."""
    with client.websocket_connect("/api/v1/ws/traffic") as ws:
        handshake = ws.receive_json()
        assert handshake["channel"] == "traffic"
        assert handshake["event_type"] == "connection.established"
        assert handshake["payload"]["status"] == "connected"

        ws.send_text("ping")
        pong = ws.receive_json()
        assert pong["channel"] == "traffic"
        assert pong["event_type"] == "pong"

        # Trigger a traffic record creation via REST and verify WS broadcast arrives
        resp = client.post(
            "/api/v1/traffic/records",
            json={
                "camera_id": "CAM-BBSR-001",
                "junction_name": "Jayadev Vihar",
                "corridor": "NH-16 Bhubaneswar-Cuttack",
                "vehicle_count": 78,
                "average_speed_kmh": 19.0,
                "occupancy_percent": 74.0,
            },
            headers=operator_headers,
        )
        assert resp.status_code == 201

        broadcast_msg = ws.receive_json()
        assert broadcast_msg["channel"] == "traffic"
        assert broadcast_msg["event_type"] == "traffic.record_created"
        assert broadcast_msg["payload"]["junction_name"] == "Jayadev Vihar"


def test_websocket_all_channel(client: TestClient) -> None:
    """Connecting to /api/v1/ws subscribes to the 'all' channel."""
    with client.websocket_connect("/api/v1/ws") as ws:
        handshake = ws.receive_json()
        assert handshake["channel"] == "all"
        assert handshake["event_type"] == "connection.established"
