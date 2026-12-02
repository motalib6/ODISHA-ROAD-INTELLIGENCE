"""Traffic, incident, and camera analytics API routes."""

from typing import Any, Optional

from fastapi import APIRouter, Depends, Query
from pymongo.database import Database

from app.core.security import require_roles
from app.database.mongodb import get_db
from app.models.domain import UserRole
from app.schemas.analytics import (
    CameraAnalyticsOut,
    DailyTrafficStatsOut,
    IncidentAnalyticsOut,
    WeeklyTrafficReportOut,
)
from app.services import analytics_service

router = APIRouter(prefix="/analytics", tags=["Analytics"])

_OPS_ROLES = [UserRole.ADMIN.value, UserRole.OPERATOR.value]


@router.get("")
def get_analytics_overview(
    corridor: Optional[str] = Query(default=None),
    db: Database = Depends(get_db),
    _current_user: dict = Depends(require_roles(_OPS_ROLES)),
) -> dict[str, Any]:
    """Return combined daily, weekly, incident, and camera analytics."""
    return analytics_service.get_analytics_overview(db=db, corridor=corridor)


@router.get("/daily", response_model=DailyTrafficStatsOut)
def get_daily_analytics(
    date: Optional[str] = Query(default=None, description="Target UTC date (YYYY-MM-DD)"),
    corridor: Optional[str] = Query(default=None),
    db: Database = Depends(get_db),
    _current_user: dict = Depends(require_roles(_OPS_ROLES)),
) -> DailyTrafficStatsOut:
    """Return daily traffic statistics."""
    return analytics_service.get_daily_traffic_stats(db=db, target_date=date, corridor=corridor)


@router.get("/weekly", response_model=WeeklyTrafficReportOut)
def get_weekly_analytics(
    corridor: Optional[str] = Query(default=None),
    db: Database = Depends(get_db),
    _current_user: dict = Depends(require_roles(_OPS_ROLES)),
) -> WeeklyTrafficReportOut:
    """Return 7-day weekly traffic report."""
    return analytics_service.get_weekly_traffic_report(db=db, corridor=corridor)


@router.get("/incidents", response_model=IncidentAnalyticsOut)
def get_incident_analytics(
    db: Database = Depends(get_db),
    _current_user: dict = Depends(require_roles(_OPS_ROLES)),
) -> IncidentAnalyticsOut:
    """Return incident verification and confidence analytics."""
    return analytics_service.get_incident_analytics(db=db)


@router.get("/cameras", response_model=CameraAnalyticsOut)
def get_camera_analytics(
    db: Database = Depends(get_db),
    _current_user: dict = Depends(require_roles(_OPS_ROLES)),
) -> CameraAnalyticsOut:
    """Return camera network health and corridor distribution analytics."""
    return analytics_service.get_camera_analytics(db=db)
