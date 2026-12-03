"""Audit log schemas for append-only compliance and operator action tracking."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class AuditLogCreate(BaseModel):
    """Payload to append an immutable record to the `audit_logs` collection."""

    model_config = ConfigDict(str_strip_whitespace=True)

    audit_id: Optional[str] = Field(default=None, max_length=64)
    actor_id: Optional[str] = Field(default=None, max_length=64)
    actor_username: Optional[str] = Field(default=None, max_length=64)
    actor_role: Optional[str] = Field(default=None, max_length=32)
    action: str = Field(..., min_length=2, max_length=120)
    resource_type: str = Field(..., min_length=2, max_length=64)
    resource_id: Optional[str] = Field(default=None, max_length=120)
    details: dict[str, Any] = Field(default_factory=dict)
    ip_address: Optional[str] = Field(default=None, max_length=64)
    status: str = Field(default="success", max_length=32)


class AuditLogOut(BaseModel):
    """Persisted audit log entry from the `audit_logs` collection."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    audit_id: str
    actor_id: Optional[str] = None
    actor_username: Optional[str] = None
    actor_role: Optional[str] = None
    action: str
    resource_type: str
    resource_id: Optional[str] = None
    details: dict[str, Any] = Field(default_factory=dict)
    ip_address: Optional[str] = None
    status: str = "success"
    created_at: datetime
