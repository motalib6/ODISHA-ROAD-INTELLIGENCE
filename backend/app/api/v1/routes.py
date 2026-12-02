"""Smart route planning API routes."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from pymongo.database import Database

from app.core.security import require_roles
from app.database.mongodb import get_db
from app.models.domain import UserRole
from app.schemas.route import (
    RoutePlanRequest,
    RoutePlanResponse,
    SmartRoutePlanRequest,
    SmartRoutePlanResponse,
)
from app.services import route_service

router = APIRouter(prefix="/routes", tags=["Routes"])

_OPS_ROLES = [UserRole.ADMIN.value, UserRole.OPERATOR.value]


@router.post("/plan", response_model=RoutePlanResponse, status_code=status.HTTP_201_CREATED)
def plan_route(
    payload: RoutePlanRequest,
    db: Database = Depends(get_db),
    _current_user: dict = Depends(require_roles(_OPS_ROLES)),
) -> RoutePlanResponse:
    """Compute a congestion-aware optimal route and alternatives."""
    return route_service.plan_route(db, payload)


@router.get("", response_model=list[RoutePlanResponse])
def list_routes(
    origin: Optional[str] = Query(default=None),
    destination: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: Database = Depends(get_db),
    _current_user: dict = Depends(require_roles(_OPS_ROLES)),
) -> list[RoutePlanResponse]:
    """List saved route plans."""
    return route_service.list_routes(db=db, origin=origin, destination=destination, limit=limit)


@router.post(
    "/intelligence/plan",
    response_model=SmartRoutePlanResponse,
    status_code=status.HTTP_200_OK,
    summary="Plan OSRM road routes with traffic congestion comparison",
)
async def plan_smart_route(
    payload: SmartRoutePlanRequest,
    db: Database = Depends(get_db),
) -> SmartRoutePlanResponse:
    """Fetch OSRM road routes, overlay traffic/DEMO congestion, and recommend the lowest-congestion route."""
    return await route_service.plan_smart_route(db=db, payload=payload)


@router.get(
    "/intelligence/history",
    response_model=list[SmartRoutePlanResponse],
    summary="List OSRM smart route search history",
)
def list_smart_route_history(
    limit: int = Query(default=50, ge=1, le=200),
    skip: int = Query(default=0, ge=0),
    db: Database = Depends(get_db),
) -> list[SmartRoutePlanResponse]:
    """List persisted smart route searches ordered by newest first."""
    return route_service.list_smart_route_history(db=db, limit=limit, skip=skip)
