"""Notification schemas for operator alerts and incident/emergency events."""

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

NotificationSeverity = Literal["info", "warning", "high", "critical"]


class NotificationCreate(BaseModel):
    """Payload to create a notification in the `notifications` collection."""

    model_config = ConfigDict(str_strip_whitespace=True)

    notification_id: Optional[str] = Field(default=None, max_length=64)
    recipient_id: Optional[str] = Field(default=None, max_length=64)
    recipient_role: Optional[str] = Field(default=None, max_length=32)
    incident_id: Optional[str] = Field(default=None, max_length=64)
    camera_id: Optional[str] = Field(default=None, max_length=64)
    title: str = Field(..., min_length=2, max_length=160)
    message: str = Field(..., min_length=2, max_length=1000)
    severity: NotificationSeverity = "info"
    channel: str = Field(default="in_app", max_length=40)
    metadata: dict[str, Any] = Field(default_factory=dict)


class NotificationOut(BaseModel):
    """Persisted notification document from the `notifications` collection."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    notification_id: str
    recipient_id: Optional[str] = None
    recipient_role: Optional[str] = None
    incident_id: Optional[str] = None
    camera_id: Optional[str] = None
    title: str
    message: str
    severity: str
    channel: str
    is_read: bool = False
    read_at: Optional[datetime] = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: Optional[datetime] = None
