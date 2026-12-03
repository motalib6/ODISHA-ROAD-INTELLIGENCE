"""Append-only repository for the `audit_logs` collection."""

from typing import Any
from uuid import uuid4

from pymongo import DESCENDING
from pymongo.database import Database

from app.core.exceptions import AppException
from app.repositories.base import BaseRepository


class AuditLogRepository(BaseRepository):
    """Append-only data access layer for `audit_logs` documents."""

    collection_name = "audit_logs"

    def __init__(self, db: Database) -> None:
        super().__init__(db, self.collection_name)

    def log_action(
        self,
        action: str,
        resource_type: str,
        resource_id: str | None = None,
        actor_id: str | None = None,
        actor_username: str | None = None,
        actor_role: str | None = None,
        details: dict[str, Any] | None = None,
        ip_address: str | None = None,
        status: str = "success",
    ) -> dict[str, Any]:
        """Append an immutable audit log entry."""
        doc: dict[str, Any] = {
            "audit_id": f"AUD-{uuid4().hex[:8].upper()}",
            "actor_id": actor_id,
            "actor_username": actor_username,
            "actor_role": actor_role,
            "action": action,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "details": dict(details or {}),
            "ip_address": ip_address,
            "status": status,
        }
        return self.insert_one(doc)

    def list_by_actor(self, actor_id: str, limit: int = 100) -> list[dict[str, Any]]:
        """List audit log entries for a given actor ordered newest first."""
        return self.find_many(
            {"actor_id": actor_id},
            sort=[("created_at", DESCENDING)],
            limit=limit,
        )

    def list_by_resource(
        self,
        resource_type: str,
        resource_id: str | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """List audit log entries for a given resource type (and optional resource_id)."""
        query: dict[str, Any] = {"resource_type": resource_type}
        if resource_id is not None:
            query["resource_id"] = resource_id
        return self.find_many(query, sort=[("created_at", DESCENDING)], limit=limit)

    def update_one(
        self,
        query: dict[str, Any],
        update: dict[str, Any],
        upsert: bool = False,
        return_after: bool = True,
    ) -> dict[str, Any] | None:
        """Disallow updates on append-only audit logs."""
        raise AppException(
            message="Audit logs are append-only and cannot be modified",
            status_code=405,
            error_code="AUDIT_LOG_IMMUTABLE",
        )
