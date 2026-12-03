"""Operator notification creation, listing, and read-receipt service."""

from datetime import datetime, timezone
from typing import Any

from pymongo import DESCENDING
from pymongo.database import Database

from app.core.exceptions import NotFoundException
from app.repositories import NotificationRepository
from app.schemas.notification import NotificationCreate, NotificationOut


def _to_notification_out(doc: dict[str, Any]) -> NotificationOut:
    """Convert a MongoDB notification document into NotificationOut."""
    return NotificationOut(
        id=str(doc.get("id") or doc.get("_id") or doc["notification_id"]),
        notification_id=str(doc["notification_id"]),
        recipient_id=doc.get("recipient_id"),
        recipient_role=doc.get("recipient_role"),
        incident_id=doc.get("incident_id"),
        camera_id=doc.get("camera_id"),
        title=str(doc["title"]),
        message=str(doc["message"]),
        severity=str(doc.get("severity", "info")),
        channel=str(doc.get("channel", "in_app")),
        is_read=bool(doc.get("is_read", False)),
        read_at=doc.get("read_at"),
        metadata=dict(doc.get("metadata") or {}),
        created_at=doc.get("created_at") or datetime.now(timezone.utc),
        updated_at=doc.get("updated_at"),
    )


def create_notification(db: Database, payload: NotificationCreate) -> NotificationOut:
    """Create and persist a new operator/admin notification."""
    repo = NotificationRepository(db)
    doc_in: dict[str, Any] = {
        "recipient_id": payload.recipient_id or payload.recipient_role or "operator",
        "recipient_role": payload.recipient_role,
        "incident_id": payload.incident_id,
        "camera_id": payload.camera_id,
        "title": payload.title,
        "message": payload.message,
        "severity": payload.severity,
        "channel": payload.channel,
        "metadata": dict(payload.metadata),
    }
    if payload.notification_id:
        doc_in["notification_id"] = payload.notification_id
    created = repo.create_notification(doc_in)
    return _to_notification_out(created)


def list_notifications(
    db: Database,
    unread_only: bool = False,
    recipient_id: str | None = None,
    recipient_role: str | None = None,
    limit: int = 50,
    skip: int = 0,
) -> list[NotificationOut]:
    """List notifications with optional unread, recipient_id, and recipient_role filters."""
    repo = NotificationRepository(db)
    if unread_only and recipient_role is None and skip == 0:
        docs = repo.list_unread(recipient_id=recipient_id, limit=limit)
        return [_to_notification_out(doc) for doc in docs]

    query: dict[str, Any] = {}
    if unread_only:
        query["is_read"] = False
    if recipient_id is not None:
        query["recipient_id"] = recipient_id
    if recipient_role is not None:
        query["recipient_role"] = recipient_role

    docs = repo.find_many(query, sort=[("created_at", DESCENDING)], skip=skip, limit=limit)
    return [_to_notification_out(doc) for doc in docs]


def mark_notification_read(db: Database, notification_id: str) -> NotificationOut:
    """Mark a notification as read by notification_id or ObjectId."""
    repo = NotificationRepository(db)
    updated = repo.mark_as_read(notification_id)
    if not updated:
        raise NotFoundException(f"Notification '{notification_id}' not found")
    return _to_notification_out(updated)
