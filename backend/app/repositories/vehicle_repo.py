"""Repository for the `vehicle_detections` collection."""

from typing import Any

from pymongo import DESCENDING
from pymongo.database import Database

from app.repositories.base import BaseRepository, utc_now


class VehicleDetectionRepository(BaseRepository):
    """Data access layer for `vehicle_detections` documents."""

    collection_name = "vehicle_detections"

    def __init__(self, db: Database) -> None:
        super().__init__(db, self.collection_name)

    def record_detection(self, detection_doc: dict[str, Any]) -> dict[str, Any]:
        """Insert a vehicle detection record with automatic UTC timestamps."""
        doc = dict(detection_doc)
        now = utc_now()
        doc.setdefault("detected_at", now)
        doc.setdefault("timestamp", doc["detected_at"])
        return self.insert_one(doc)

    def list_by_camera(
        self,
        camera_id: str,
        skip: int = 0,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """List recent vehicle detections for a specific camera."""
        return self.find_many(
            {"camera_id": camera_id},
            sort=[("detected_at", DESCENDING)],
            skip=skip,
            limit=limit,
        )

    def list_recent(
        self,
        query: dict[str, Any] | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """List recent vehicle detections matching an optional filter."""
        return self.find_many(
            query or {},
            sort=[("detected_at", DESCENDING)],
            limit=limit,
        )
