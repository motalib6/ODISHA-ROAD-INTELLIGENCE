"""Operator and admin notification endpoints."""

from typing import Any, Optional

from fastapi import APIRouter, Depends, Query
from pymongo.database import Database

from app.core.security import require_roles
from app.database.mongodb import get_db
from app.models.domain import UserRole
from app.schemas.notification import NotificationOut
from app.services import notification_service

router = APIRouter(prefix="/notifications", tags=["Notifications"])

_OPS_ROLES = [UserRole.ADMIN.value, UserRole.OPERATOR.value]


@router.get("", response_model=list[NotificationOut], summary="List operator/admin notifications")
def list_notifications(
    unread_only: bool = Query(default=False, description="Return only unread notifications"),
    recipient_id: Optional[str] = Query(default=None),
    recipient_role: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    skip: int = Query(default=0, ge=0),
    db: Database = Depends(get_db),
    _current_user: dict[str, Any] = Depends(require_roles(_OPS_ROLES)),
) -> list[NotificationOut]:
    """List notifications (optionally filtered to unread only) for authenticated operators/admins."""
    return notification_service.list_notifications(
        db=db,
        unread_only=unread_only,
        recipient_id=recipient_id,
        recipient_role=recipient_role,
        limit=limit,
        skip=skip,
    )


@router.patch(
    "/{notification_id}/read",
    response_model=NotificationOut,
    summary="Mark a notification as read",
)
def mark_notification_read(
    notification_id: str,
    db: Database = Depends(get_db),
    _current_user: dict[str, Any] = Depends(require_roles(_OPS_ROLES)),
) -> NotificationOut:
    """Mark a notification as read (authenticated operator or admin)."""
    return notification_service.mark_notification_read(db=db, notification_id=notification_id)
