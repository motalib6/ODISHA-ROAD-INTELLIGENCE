"""Core domain enums and system-wide constants."""

from enum import Enum

DEMO_TAG = "DEMO"
DEFAULT_SIMULATION_NOTICE = (
    "SIMULATED 108/112 HANDOFF — Pilot demonstration mode only; "
    "no live emergency dispatch service was contacted."
)


class UserRole(str, Enum):
    """Authorized system user roles."""

    ADMIN = "admin"
    OPERATOR = "operator"


class CameraStatus(str, Enum):
    """Operational status of a roadside AI camera node."""

    ONLINE = "online"
    OFFLINE = "offline"
    MAINTENANCE = "maintenance"


class CongestionLevel(str, Enum):
    """Traffic congestion classification."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class IncidentStatus(str, Enum):
    """Verification lifecycle state of an AI-detected accident candidate."""

    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"


class EmergencyStatus(str, Enum):
    """Lifecycle state of a simulated emergency handoff record."""

    PREPARED = "prepared"
    HANDOFF_SIMULATED = "handoff_simulated"
    DISPATCHED_SIMULATED = "dispatched_simulated"
    RESOLVED = "resolved"
