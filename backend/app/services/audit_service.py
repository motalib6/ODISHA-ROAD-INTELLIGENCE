"""Append-only audit logging service for sensitive security and operational actions."""

from datetime import datetime, timezone
from typing import Any

from pymongo import DESCENDING
from pymongo.database import Database

from app.core.logging import get_logger
from app.repositories import AuditLogRepository
from app.schemas.audit import AuditLogOut

logger = get_logger(__name__)


def _to_audit_out(doc: dict[str, Any]) -> AuditLogOut:
    """Convert a MongoDB audit_logs document into AuditLogOut."""
    return AuditLogOut(
        id=str(doc.get("id") or doc.get("_id") or doc["audit_id"]),
        audit_id=str(doc["audit_id"]),
        actor_id=doc.get("actor_id"),
        actor_username=doc.get("actor_username"),
        actor_role=doc.get("actor_role"),
        action=str(doc["action"]),
        resource_type=str(doc["resource_type"]),
        resource_id=doc.get("resource_id"),
        details=dict(doc.get("details") or {}),
        ip_address=doc.get("ip_address"),
        status=str(doc.get("status", "success")),
        created_at=doc.get("created_at") or datetime.now(timezone.utc),
    )


def record_audit_log(
    db: Database,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    actor: dict[str, Any] | None = None,
    details: dict[str, Any] | None = None,
    ip_address: str | None = None,
    status: str = "success",
) -> AuditLogOut:
    """Append an immutable audit log entry via AuditLogRepository."""
    repo = AuditLogRepository(db)
    actor_id = "system"
    actor_username: str | None = None
    actor_role: str | None = None
    if actor:
        actor_id = str(actor.get("id") or actor.get("_id") or actor.get("username") or "system")
        actor_username = actor.get("username")
        actor_role = str(actor.get("role")) if actor.get("role") is not None else None

    effective_resource_id = resource_id or actor_id or "system"
    created = repo.log_action(
        action=action,
        resource_type=resource_type,
        resource_id=effective_resource_id,
        actor_id=actor_id,
        actor_username=actor_username,
        actor_role=actor_role,
        details=details,
        ip_address=ip_address,
        status=status,
    )
    return _to_audit_out(created)


def safe_record_audit_log(
    db: Database,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    actor: dict[str, Any] | None = None,
    details: dict[str, Any] | None = None,
    ip_address: str | None = None,
    status: str = "success",
) -> None:
    """Best-effort audit log helper that never breaks primary business flows."""
    try:
        record_audit_log(
            db=db,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            actor=actor,
            details=details,
            ip_address=ip_address,
            status=status,
        )
    except Exception as exc:
        logger.warning("Audit log write failed for action '%s': %s", action, exc)


def list_audit_logs(
    db: Database,
    actor_id: str | None = None,
    resource_type: str | None = None,
    resource_id: str | None = None,
    action: str | None = None,
    limit: int = 100,
    skip: int = 0,
) -> list[AuditLogOut]:
    """List append-only audit logs ordered newest first."""
    repo = AuditLogRepository(db)
    if actor_id and not resource_type and not action and skip == 0:
        docs = repo.list_by_actor(actor_id=actor_id, limit=limit)
        return [_to_audit_out(doc) for doc in docs]
    if resource_type and not actor_id and not action and skip == 0:
        docs = repo.list_by_resource(resource_type=resource_type, resource_id=resource_id, limit=limit)
        return [_to_audit_out(doc) for doc in docs]

    query: dict[str, Any] = {}
    if actor_id:
        query["actor_id"] = actor_id
    if resource_type:
        query["resource_type"] = resource_type
    if resource_id:
        query["resource_id"] = resource_id
    if action:
        query["action"] = action

    docs = repo.find_many(query, sort=[("created_at", DESCENDING)], skip=skip, limit=limit)
    return [_to_audit_out(doc) for doc in docs]
