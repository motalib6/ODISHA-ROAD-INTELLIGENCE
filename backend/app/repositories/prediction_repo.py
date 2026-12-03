"""Repository for the `traffic_predictions` collection."""

from typing import Any

from pymongo import DESCENDING
from pymongo.database import Database

from app.repositories.base import BaseRepository


class TrafficPredictionRepository(BaseRepository):
    """Data access layer for `traffic_predictions` documents."""

    collection_name = "traffic_predictions"

    def __init__(self, db: Database) -> None:
        super().__init__(db, self.collection_name)

    def record_prediction(self, prediction_doc: dict[str, Any]) -> dict[str, Any]:
        """Insert a congestion prediction document."""
        return self.insert_one(prediction_doc)

    def list_by_junction(
        self,
        junction_id: str,
        skip: int = 0,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """List predictions for a specific junction ordered newest first."""
        return self.find_many(
            {"junction_id": junction_id},
            sort=[("created_at", DESCENDING)],
            skip=skip,
            limit=limit,
        )

    def list_recent(self, limit: int = 50) -> list[dict[str, Any]]:
        """List most recent traffic predictions across all junctions."""
        return self.find_many({}, sort=[("created_at", DESCENDING)], limit=limit)
