"""Admin-only append-only audit log inspection endpoints."""

from typing import Any, Optional

from fastapi import APIRouter, Depends, Query
from pymongo.database import Database

from app.core.security import require_roles
from app.database.mongodb import get_db
from app.models.domain import UserRole
from app.schemas.audit import AuditLogOut
from app.services import audit_service

router = APIRouter(prefix="/audit-logs", tags=["Audit Logs"])


@router.get("", response_model=list[AuditLogOut], summary="List append-only audit logs (admin only)")
def list_audit_logs(
    actor_id: Optional[str] = Query(default=None),
    resource_type: Optional[str] = Query(default=None),
    resource_id: Optional[str] = Query(default=None),
    action: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    skip: int = Query(default=0, ge=0),
    db: Database = Depends(get_db),
    _admin: dict[str, Any] = Depends(require_roles([UserRole.ADMIN.value])),
) -> list[AuditLogOut]:
    """List immutable security and operational audit logs (admin role required)."""
    return audit_service.list_audit_logs(
        db=db,
        actor_id=actor_id,
        resource_type=resource_type,
        resource_id=resource_id,
        action=action,
        limit=limit,
        skip=skip,
    )
