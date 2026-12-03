"""Repository for the `notifications` collection."""

from datetime import datetime
from typing import Any
from uuid import uuid4

from bson import ObjectId
from pymongo import DESCENDING
from pymongo.database import Database

from app.repositories.base import BaseRepository, utc_now


class NotificationRepository(BaseRepository):
    """Data access layer for `notifications` documents."""

    collection_name = "notifications"

    def __init__(self, db: Database) -> None:
        super().__init__(db, self.collection_name)

    def create_notification(self, notification_doc: dict[str, Any]) -> dict[str, Any]:
        """Insert a new unread notification."""
        doc = dict(notification_doc)
        doc.setdefault("notification_id", f"NTF-{uuid4().hex[:8].upper()}")
        doc.setdefault("is_read", False)
        doc.setdefault("read_at", None)
        return self.insert_one(doc)

    def mark_as_read(
        self,
        notification_id: str,
        read_at: datetime | None = None,
    ) -> dict[str, Any] | None:
        """Mark a notification as read by `notification_id` or `_id`."""
        ts = read_at or utc_now()
        updates = {"is_read": True, "read_at": ts}
        updated = self.update_one({"notification_id": notification_id}, updates)
        if updated is None and ObjectId.is_valid(notification_id):
            updated = self.update_one({"_id": ObjectId(notification_id)}, updates)
        return updated

    def list_unread(
        self,
        recipient_id: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """List unread notifications ordered newest first."""
        query: dict[str, Any] = {"is_read": False}
        if recipient_id is not None:
            query["recipient_id"] = recipient_id
        return self.find_many(query, sort=[("created_at", DESCENDING)], limit=limit)
