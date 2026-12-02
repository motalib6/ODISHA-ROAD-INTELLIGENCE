"""Pydantic v2 request and response schemas for Odisha Road Intelligence."""

from app.schemas.accident import (
    AccidentCandidateCreate,
    AccidentOut,
    GPSLocation,
    VerificationActionRequest,
    VerificationHistoryEntry,
)
from app.schemas.analytics import (
    CameraAnalyticsOut,
    DailyTrafficStatsOut,
    IncidentAnalyticsOut,
    WeeklyTrafficReportOut,
)
from app.schemas.auth import LoginRequest, TokenResponse, UserCreate, UserOut
from app.schemas.camera import (
    CameraCreate,
    CameraLocation,
    CameraOut,
    CameraStatusUpdate,
    CameraUpdate,
)
from app.schemas.emergency import (
    EmergencyHandoffRequest,
    EmergencyPrepareRequest,
    EmergencyRecordOut,
    EmergencyStatusUpdate,
)
from app.schemas.route import RouteAlternativeOut, RoutePlanRequest, RoutePlanResponse
from app.schemas.traffic import (
    JunctionTrafficStats,
    PredictionRecordCreate,
    PredictionRecordOut,
    TrafficClassificationIn,
    TrafficRecordOut,
)
from app.schemas.vehicle import (
    CameraVehicleStats,
    TrafficOccupancyCreate,
    TrafficOccupancyOut,
    VehicleCategoryCounts,
    VehicleDetectionCreate,
    VehicleDetectionOut,
)

__all__ = [
    "LoginRequest",
    "TokenResponse",
    "UserCreate",
    "UserOut",
    "CameraLocation",
    "CameraCreate",
    "CameraUpdate",
    "CameraStatusUpdate",
    "CameraOut",
    "VehicleCategoryCounts",
    "VehicleDetectionCreate",
    "VehicleDetectionOut",
    "CameraVehicleStats",
    "TrafficOccupancyCreate",
    "TrafficOccupancyOut",
    "TrafficClassificationIn",
    "TrafficRecordOut",
    "JunctionTrafficStats",
    "PredictionRecordCreate",
    "PredictionRecordOut",
    "GPSLocation",
    "AccidentCandidateCreate",
    "VerificationActionRequest",
    "VerificationHistoryEntry",
    "AccidentOut",
    "RoutePlanRequest",
    "RouteAlternativeOut",
    "RoutePlanResponse",
    "EmergencyPrepareRequest",
    "EmergencyHandoffRequest",
    "EmergencyStatusUpdate",
    "EmergencyRecordOut",
    "DailyTrafficStatsOut",
    "WeeklyTrafficReportOut",
    "IncidentAnalyticsOut",
    "CameraAnalyticsOut",
]
