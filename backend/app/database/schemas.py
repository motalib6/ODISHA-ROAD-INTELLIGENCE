"""MongoDB BSON $jsonSchema validators and GeoJSON definitions for all 10 core collections."""

from copy import deepcopy
from typing import Any

TARGET_COLLECTIONS: tuple[str, ...] = (
    "users",
    "cameras",
    "vehicle_detections",
    "traffic_logs",
    "traffic_predictions",
    "accident_incidents",
    "routes",
    "emergency_events",
    "notifications",
    "audit_logs",
)

GEOJSON_POINT_SCHEMA: dict[str, Any] = {
    "bsonType": "object",
    "required": ["type", "coordinates"],
    "properties": {
        "type": {
            "enum": ["Point"],
            "description": "GeoJSON geometry type; must be 'Point'.",
        },
        "coordinates": {
            "bsonType": "array",
            "minItems": 2,
            "maxItems": 2,
            "items": [
                {
                    "bsonType": ["double", "int", "decimal"],
                    "minimum": -180,
                    "maximum": 180,
                    "description": "Longitude in decimal degrees [-180, 180].",
                },
                {
                    "bsonType": ["double", "int", "decimal"],
                    "minimum": -90,
                    "maximum": 90,
                    "description": "Latitude in decimal degrees [-90, 90].",
                },
            ],
            "description": "GeoJSON Point coordinates as [longitude, latitude].",
        },
    },
}

_NUMBER_TYPES: list[str] = ["double", "int", "decimal"]

COLLECTION_VALIDATORS: dict[str, dict[str, Any]] = {
    "users": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["username", "hashed_password", "role", "is_active", "created_at"],
            "properties": {
                "username": {"bsonType": "string", "minLength": 1},
                "email": {"bsonType": ["string", "null"]},
                "full_name": {"bsonType": ["string", "null"]},
                "hashed_password": {"bsonType": "string", "minLength": 1},
                "role": {"enum": ["admin", "operator"]},
                "is_active": {"bsonType": "bool"},
                "demo_tag": {"bsonType": ["string", "null"]},
                "last_login": {"bsonType": ["date", "null"]},
                "created_at": {"bsonType": "date"},
                "updated_at": {"bsonType": ["date", "null"]},
            },
        }
    },
    "cameras": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["camera_id", "name", "location", "corridor", "status", "created_at"],
            "properties": {
                "camera_id": {"bsonType": "string", "minLength": 1},
                "name": {"bsonType": "string", "minLength": 1},
                "location": deepcopy(GEOJSON_POINT_SCHEMA),
                "junction_name": {"bsonType": ["string", "null"]},
                "corridor": {"bsonType": "string", "minLength": 1},
                "city": {"bsonType": ["string", "null"]},
                "district": {"bsonType": ["string", "null"]},
                "stream_url": {"bsonType": ["string", "null"]},
                "status": {"enum": ["online", "offline", "maintenance"]},
                "fps": {"bsonType": ["int", "null"], "minimum": 1},
                "resolution": {"bsonType": ["string", "null"]},
                "ai_enabled": {"bsonType": "bool"},
                "tags": {"bsonType": "array", "items": {"bsonType": "string"}},
                "demo_tag": {"bsonType": ["string", "null"]},
                "last_heartbeat": {"bsonType": ["date", "null"]},
                "created_at": {"bsonType": "date"},
                "updated_at": {"bsonType": ["date", "null"]},
            },
        }
    },
    "vehicle_detections": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["camera_id", "vehicle_type", "timestamp", "created_at"],
            "properties": {
                "camera_id": {"bsonType": "string", "minLength": 1},
                "vehicle_type": {"bsonType": "string", "minLength": 1},
                "track_id": {"bsonType": ["int", "string", "null"]},
                "confidence": {"bsonType": _NUMBER_TYPES, "minimum": 0, "maximum": 1},
                "bbox": {
                    "bsonType": "array",
                    "items": {"bsonType": _NUMBER_TYPES},
                },
                "speed_kmh": {"bsonType": _NUMBER_TYPES, "minimum": 0},
                "lane": {"bsonType": ["string", "null"]},
                "frame_number": {"bsonType": ["int", "null"], "minimum": 0},
                "timestamp": {"bsonType": "date"},
                "demo_tag": {"bsonType": ["string", "null"]},
                "created_at": {"bsonType": "date"},
                "updated_at": {"bsonType": ["date", "null"]},
            },
        }
    },
    "traffic_logs": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": [
                "camera_id",
                "junction_name",
                "congestion_level",
                "recorded_at",
                "created_at",
            ],
            "properties": {
                "camera_id": {"bsonType": "string", "minLength": 1},
                "junction_name": {"bsonType": "string", "minLength": 1},
                "vehicle_counts": {"bsonType": "object"},
                "road_occupancy": {"bsonType": _NUMBER_TYPES, "minimum": 0, "maximum": 100},
                "avg_speed_kmh": {"bsonType": _NUMBER_TYPES, "minimum": 0},
                "congestion_level": {"enum": ["low", "medium", "high"]},
                "recorded_at": {"bsonType": "date"},
                "demo_tag": {"bsonType": ["string", "null"]},
                "created_at": {"bsonType": "date"},
                "updated_at": {"bsonType": ["date", "null"]},
            },
        }
    },
    "traffic_predictions": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": [
                "camera_id",
                "junction_id",
                "target_time",
                "predicted_congestion",
                "created_at",
            ],
            "properties": {
                "camera_id": {"bsonType": "string", "minLength": 1},
                "junction_id": {"bsonType": "string", "minLength": 1},
                "junction_name": {"bsonType": ["string", "null"]},
                "target_time": {"bsonType": "date"},
                "horizon_minutes": {"bsonType": "int", "minimum": 1},
                "predicted_congestion": {"enum": ["low", "medium", "high"]},
                "predicted_occupancy": {"bsonType": _NUMBER_TYPES, "minimum": 0, "maximum": 100},
                "predicted_speed_kmh": {"bsonType": _NUMBER_TYPES, "minimum": 0},
                "confidence": {"bsonType": _NUMBER_TYPES, "minimum": 0, "maximum": 1},
                "model_version": {"bsonType": ["string", "null"]},
                "demo_tag": {"bsonType": ["string", "null"]},
                "created_at": {"bsonType": "date"},
                "updated_at": {"bsonType": ["date", "null"]},
            },
        }
    },
    "accident_incidents": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": [
                "incident_id",
                "camera_id",
                "location",
                "incident_type",
                "confidence_score",
                "detection_timestamp",
                "verification_status",
                "created_at",
            ],
            "properties": {
                "incident_id": {"bsonType": "string", "minLength": 1},
                "camera_id": {"bsonType": "string", "minLength": 1},
                "location": deepcopy(GEOJSON_POINT_SCHEMA),
                "incident_type": {"bsonType": "string", "minLength": 1},
                "severity": {"enum": ["low", "medium", "high", "critical"]},
                "confidence_score": {"bsonType": _NUMBER_TYPES, "minimum": 0, "maximum": 1},
                "evidence_reference": {"bsonType": ["string", "null"]},
                "dedup_key": {"bsonType": ["string", "null"]},
                "detection_timestamp": {"bsonType": "date"},
                "verification_status": {"enum": ["pending", "verified", "rejected"]},
                "verified_by": {"bsonType": ["string", "null"]},
                "verification_timestamp": {"bsonType": ["date", "null"]},
                "rejection_reason": {"bsonType": ["string", "null"]},
                "description": {"bsonType": ["string", "null"]},
                "created_at": {"bsonType": "date"},
                "updated_at": {"bsonType": ["date", "null"]},
            },
        }
    },
    "routes": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["origin", "destination", "created_at"],
            "properties": {
                "route_id": {"bsonType": ["string", "null"]},
                "origin": {"bsonType": "string", "minLength": 1},
                "destination": {"bsonType": "string", "minLength": 1},
                "origin_location": deepcopy(GEOJSON_POINT_SCHEMA),
                "destination_location": deepcopy(GEOJSON_POINT_SCHEMA),
                "waypoints": {
                    "bsonType": "array",
                    "items": deepcopy(GEOJSON_POINT_SCHEMA),
                },
                "distance_km": {"bsonType": _NUMBER_TYPES, "minimum": 0},
                "estimated_duration_min": {"bsonType": _NUMBER_TYPES, "minimum": 0},
                "congestion_score": {"bsonType": _NUMBER_TYPES, "minimum": 0},
                "avoided_incidents": {"bsonType": "array", "items": {"bsonType": "string"}},
                "geometry": {"bsonType": "object"},
                "demo_tag": {"bsonType": ["string", "null"]},
                "created_at": {"bsonType": "date"},
                "updated_at": {"bsonType": ["date", "null"]},
            },
        }
    },
    "emergency_events": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": [
                "incident_id",
                "notification_status",
                "response_status",
                "handoff_type",
                "created_at",
            ],
            "properties": {
                "event_id": {"bsonType": ["string", "null"]},
                "incident_id": {"bsonType": "string", "minLength": 1},
                "notification_status": {"enum": ["pending", "sent", "delivered", "failed"]},
                "response_status": {
                    "enum": [
                        "prepared",
                        "handoff_simulated",
                        "dispatched_simulated",
                        "acknowledged",
                        "resolved",
                    ]
                },
                "handoff_type": {"bsonType": "string", "minLength": 1},
                "simulation_notice": {"bsonType": ["string", "null"]},
                "dispatch_unit": {"bsonType": ["string", "null"]},
                "acknowledged_at": {"bsonType": ["date", "null"]},
                "resolved_at": {"bsonType": ["date", "null"]},
                "notes": {"bsonType": ["string", "null"]},
                "created_at": {"bsonType": "date"},
                "updated_at": {"bsonType": ["date", "null"]},
            },
        }
    },
    "notifications": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["recipient_id", "title", "message", "severity", "is_read", "created_at"],
            "properties": {
                "notification_id": {"bsonType": ["string", "null"]},
                "recipient_id": {"bsonType": "string", "minLength": 1},
                "incident_id": {"bsonType": ["string", "null"]},
                "title": {"bsonType": "string", "minLength": 1},
                "message": {"bsonType": "string", "minLength": 1},
                "severity": {"enum": ["info", "warning", "high", "critical"]},
                "channel": {"bsonType": ["string", "null"]},
                "is_read": {"bsonType": "bool"},
                "read_at": {"bsonType": ["date", "null"]},
                "created_at": {"bsonType": "date"},
                "updated_at": {"bsonType": ["date", "null"]},
            },
        }
    },
    "audit_logs": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["actor_id", "action", "resource_type", "resource_id", "created_at"],
            "properties": {
                "actor_id": {"bsonType": "string", "minLength": 1},
                "actor_role": {"bsonType": ["string", "null"]},
                "action": {"bsonType": "string", "minLength": 1},
                "resource_type": {"bsonType": "string", "minLength": 1},
                "resource_id": {"bsonType": "string", "minLength": 1},
                "status": {"bsonType": ["string", "null"]},
                "details": {"bsonType": "object"},
                "ip_address": {"bsonType": ["string", "null"]},
                "created_at": {"bsonType": "date"},
                "updated_at": {"bsonType": ["date", "null"]},
            },
        }
    },
}


def get_validator(collection_name: str) -> dict[str, Any] | None:
    """Return a copy of the BSON $jsonSchema validator for a collection, if defined."""
    validator = COLLECTION_VALIDATORS.get(collection_name)
    return deepcopy(validator) if validator is not None else None


def get_all_validators() -> dict[str, dict[str, Any]]:
    """Return a deep copy of all collection $jsonSchema validators."""
    return deepcopy(COLLECTION_VALIDATORS)
