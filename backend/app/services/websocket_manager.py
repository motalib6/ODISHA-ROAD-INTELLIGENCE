"""WebSocket connection manager for live telemetry and alert channels."""

from datetime import datetime, timezone
from typing import Any

from fastapi import WebSocket

from app.core.logging import get_logger

logger = get_logger(__name__)

VALID_CHANNELS: frozenset[str] = frozenset({"vehicles", "traffic", "accidents", "emergency", "all"})


class ConnectionManager:
    """Manages active WebSocket clients grouped by broadcast channel."""

    def __init__(self) -> None:
        self.active_connections: dict[str, set[WebSocket]] = {
            channel: set() for channel in VALID_CHANNELS
        }

    @staticmethod
    def validate_channel(channel: str) -> str:
        """Validate and normalize a WebSocket channel name."""
        normalized = (channel or "all").strip().lower()
        if normalized not in VALID_CHANNELS:
            raise ValueError(
                f"Unsupported WebSocket channel '{channel}'. Expected one of: {sorted(VALID_CHANNELS)}"
            )
        return normalized

    async def connect(self, websocket: WebSocket, channel: str = "all") -> str:
        """Accept a WebSocket connection and register it under the target channel."""
        normalized = self.validate_channel(channel)
        await websocket.accept()
        self.active_connections[normalized].add(websocket)
        logger.info("WebSocket client connected", extra={"channel": normalized})
        return normalized

    def disconnect(self, websocket: WebSocket, channel: str = "all") -> None:
        """Remove a WebSocket connection from the specified channel."""
        normalized = (channel or "all").strip().lower()
        if normalized in self.active_connections:
            self.active_connections[normalized].discard(websocket)
        else:
            for sockets in self.active_connections.values():
                sockets.discard(websocket)
        logger.info("WebSocket client disconnected", extra={"channel": normalized})

    async def send_personal_message(self, message: dict[str, Any], websocket: WebSocket) -> None:
        """Send a JSON payload to a single WebSocket client."""
        await websocket.send_json(message)

    async def broadcast_event(
        self,
        channel: str,
        event_type: str,
        payload: dict[str, Any],
    ) -> None:
        """Broadcast an event envelope to subscribers of `channel` and `all`."""
        normalized = self.validate_channel(channel)
        message = {
            "channel": normalized,
            "event_type": event_type,
            "payload": payload,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        targets = set(self.active_connections.get(normalized, set()))
        if normalized != "all":
            targets.update(self.active_connections.get("all", set()))

        stale: list[tuple[str, WebSocket]] = []
        for ws in targets:
            try:
                await ws.send_json(message)
            except Exception:
                for ch, sockets in self.active_connections.items():
                    if ws in sockets:
                        stale.append((ch, ws))

        for ch, ws in stale:
            self.active_connections[ch].discard(ws)


ws_manager = ConnectionManager()
manager = ws_manager
