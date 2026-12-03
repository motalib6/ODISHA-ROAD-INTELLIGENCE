"""Repository for the `emergency_events` collection."""

from datetime import datetime
from typing import Any

from pymongo import DESCENDING
from pymongo.database import Database

from app.models.domain import DEFAULT_SIMULATION_NOTICE
from app.repositories.base import BaseRepository


class EmergencyEventRepository(BaseRepository):
    """Data access layer for `emergency_events` documents."""

    collection_name = "emergency_events"

    def __init__(self, db: Database) -> None:
        super().__init__(db, self.collection_name)

    def find_by_incident_id(self, incident_id: str) -> dict[str, Any] | None:
        """Fetch an emergency event associated with `incident_id`."""
        return self.find_one({"incident_id": incident_id})

    def create_event(self, event_doc: dict[str, Any]) -> dict[str, Any]:
        """Insert a simulated emergency handoff event."""
        doc = dict(event_doc)
        doc.setdefault("notification_status", "pending")
        doc.setdefault("response_status", "prepared")
        doc.setdefault("handoff_type", "108/112_simulated")
        doc["simulated"] = True
        doc.setdefault("simulation_notice", DEFAULT_SIMULATION_NOTICE)
        return self.insert_one(doc)

    def update_status(
        self,
        incident_id: str,
        notification_status: str | None = None,
        response_status: str | None = None,
        acknowledged_at: datetime | None = None,
        resolved_at: datetime | None = None,
        notes: str | None = None,
    ) -> dict[str, Any] | None:
        """Update notification/response status and lifecycle timestamps for an emergency event."""
        updates: dict[str, Any] = {}
        if notification_status is not None:
            updates["notification_status"] = notification_status
        if response_status is not None:
            updates["response_status"] = response_status
        if acknowledged_at is not None:
            updates["acknowledged_at"] = acknowledged_at
        if resolved_at is not None:
            updates["resolved_at"] = resolved_at
        if notes is not None:
            updates["notes"] = notes
        if not updates:
            return self.find_by_incident_id(incident_id)
        return self.update_one({"incident_id": incident_id}, updates)

    def list_events(
        self,
        response_status: str | None = None,
        notification_status: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """List emergency events ordered newest first."""
        query: dict[str, Any] = {}
        if response_status is not None:
            query["response_status"] = response_status
        if notification_status is not None:
            query["notification_status"] = notification_status
        return self.find_many(query, sort=[("created_at", DESCENDING)], skip=skip, limit=limit)
