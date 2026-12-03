"""Repository for the `traffic_logs` collection."""

from typing import Any

from pymongo import DESCENDING
from pymongo.database import Database

from app.repositories.base import BaseRepository, utc_now


class TrafficLogRepository(BaseRepository):
    """Data access layer for `traffic_logs` documents."""

    collection_name = "traffic_logs"

    def __init__(self, db: Database) -> None:
        super().__init__(db, self.collection_name)

    def record_log(self, log_doc: dict[str, Any]) -> dict[str, Any]:
        """Insert a traffic log entry with automatic `recorded_at` and `created_at` UTC timestamps."""
        doc = dict(log_doc)
        doc.setdefault("recorded_at", utc_now())
        return self.insert_one(doc)

    def list_by_camera(
        self,
        camera_id: str,
        skip: int = 0,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """Fetch traffic logs for a given camera ordered newest first."""
        return self.find_many(
            {"camera_id": camera_id},
            sort=[("recorded_at", DESCENDING)],
            skip=skip,
            limit=limit,
        )

    def list_by_junction(
        self,
        junction_name: str,
        skip: int = 0,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """Fetch traffic logs for a given junction ordered newest first."""
        return self.find_many(
            {"junction_name": junction_name},
            sort=[("recorded_at", DESCENDING)],
            skip=skip,
            limit=limit,
        )

    def list_recent(
        self,
        camera_id: str | None = None,
        junction_name: str | None = None,
        congestion_level: str | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """Query recent traffic logs with optional camera, junction, and congestion filters."""
        query: dict[str, Any] = {}
        if camera_id is not None:
            query["camera_id"] = camera_id
        if junction_name is not None:
            query["junction_name"] = junction_name
        if congestion_level is not None:
            query["congestion_level"] = congestion_level
        return self.find_many(query, sort=[("recorded_at", DESCENDING)], limit=limit)
