"""API v1 router aggregating all domain routers."""

from fastapi import APIRouter

from app.api.v1 import (
    accidents,
    analytics,
    audit_logs,
    auth,
    cameras,
    emergency,
    health,
    notifications,
    routes,
    traffic,
    vehicles,
    video_detection,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(cameras.router)
api_router.include_router(vehicles.router)
api_router.include_router(video_detection.router)
api_router.include_router(traffic.router)
api_router.include_router(accidents.router)
api_router.include_router(routes.router)
api_router.include_router(emergency.router)
api_router.include_router(analytics.router)
api_router.include_router(notifications.router)
api_router.include_router(audit_logs.router)
