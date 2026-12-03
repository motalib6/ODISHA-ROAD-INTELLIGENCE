"""MongoDB repository layer exporting BaseRepository and all 10 collection repositories."""

from app.repositories.accident_repo import AccidentIncidentRepository
from app.repositories.audit_repo import AuditLogRepository
from app.repositories.base import BaseRepository, normalize_document, normalize_object_id, utc_now
from app.repositories.camera_repo import CameraRepository
from app.repositories.emergency_repo import EmergencyEventRepository
from app.repositories.notification_repo import NotificationRepository
from app.repositories.prediction_repo import TrafficPredictionRepository
from app.repositories.route_repo import RouteRepository
from app.repositories.traffic_repo import TrafficLogRepository
from app.repositories.user_repo import UserRepository
from app.repositories.vehicle_repo import VehicleDetectionRepository

__all__ = [
    "BaseRepository",
    "utc_now",
    "normalize_object_id",
    "normalize_document",
    "UserRepository",
    "CameraRepository",
    "VehicleDetectionRepository",
    "TrafficLogRepository",
    "TrafficPredictionRepository",
    "AccidentIncidentRepository",
    "RouteRepository",
    "EmergencyEventRepository",
    "NotificationRepository",
    "AuditLogRepository",
]
