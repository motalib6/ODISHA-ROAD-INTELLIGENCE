"""PyMongo connection management, FastAPI dependency, health ping, and index initialization."""

from collections.abc import Generator
import re
import time

from pymongo import ASCENDING, DESCENDING, GEOSPHERE, MongoClient
from pymongo.database import Database
from pymongo.errors import ConnectionFailure, PyMongoError, ServerSelectionTimeoutError

from app.core.config import settings
from app.core.exceptions import DatabaseUnavailableException
from app.core.logging import get_logger

logger = get_logger(__name__)

_client: MongoClient | None = None
_URI_CREDENTIALS_RE = re.compile(r"(mongodb(?:\+srv)?://)([^/@:]+):([^/@]*)@")


def redact_mongodb_uri(uri: str) -> str:
    """Mask username and password in a MongoDB connection URI before any logging."""
    return _URI_CREDENTIALS_RE.sub(r"\1***:***@", uri)


def get_client() -> MongoClient:
    """Return a singleton PyMongo MongoClient configured from settings."""
    global _client
    if _client is None:
        try:
            _client = MongoClient(
                settings.MONGODB_URI,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=5000,
                retryWrites=True,
            )
        except (ConnectionFailure, ServerSelectionTimeoutError, PyMongoError) as exc:
            logger.error(
                "Failed to initialize MongoDB client for %s (%s)",
                redact_mongodb_uri(settings.MONGODB_URI),
                type(exc).__name__,
            )
            raise DatabaseUnavailableException(
                "Unable to initialize MongoDB connection"
            ) from exc
    return _client


def get_database() -> Database:
    """Return the configured MongoDB database instance."""
    return get_client()[settings.MONGODB_DB_NAME]


def get_db() -> Generator[Database, None, None]:
    """FastAPI dependency yielding the active MongoDB database."""
    yield get_database()


def close_client() -> None:
    """Close the singleton MongoClient if open."""
    global _client
    if _client is not None:
        _client.close()
        _client = None


def ping_database(db: Database | None = None) -> tuple[bool, float | None]:
    """Ping MongoDB and return (is_connected, latency_ms) without exposing credentials."""
    start = time.perf_counter()
    try:
        database = db if db is not None else get_database()
        database.command("ping")
        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
        return True, latency_ms
    except (ConnectionFailure, ServerSelectionTimeoutError, PyMongoError) as exc:
        logger.warning("MongoDB health ping failed (%s)", type(exc).__name__)
        return False, None
    except Exception as exc:
        logger.warning("Unexpected MongoDB health ping error (%s)", type(exc).__name__)
        return False, None


def ensure_indexes(db: Database | None = None) -> None:
    """Create idempotent indexes across all 10 core collections and legacy collections."""
    try:
        database = db if db is not None else get_database()

        # 1. users
        database["users"].create_index([("username", ASCENDING)], unique=True)
        database["users"].create_index([("email", ASCENDING)], unique=True, sparse=True)
        database["users"].create_index([("role", ASCENDING)])

        # 2. cameras
        database["cameras"].create_index([("camera_id", ASCENDING)], unique=True)
        database["cameras"].create_index(
            [("location", GEOSPHERE)],
            partialFilterExpression={"location.type": "Point"},
        )
        database["cameras"].create_index([("status", ASCENDING)])
        database["cameras"].create_index([("corridor", ASCENDING)])

        # 3. vehicle_detections
        database["vehicle_detections"].create_index(
            [("camera_id", ASCENDING), ("timestamp", DESCENDING)]
        )
        database["vehicle_detections"].create_index([("vehicle_type", ASCENDING)])
        database["vehicle_detections"].create_index([("track_id", ASCENDING)], sparse=True)

        # 4. traffic_logs
        database["traffic_logs"].create_index(
            [("camera_id", ASCENDING), ("recorded_at", DESCENDING)]
        )
        database["traffic_logs"].create_index([("congestion_level", ASCENDING)])
        database["traffic_logs"].create_index([("junction_name", ASCENDING)])

        # 5. traffic_predictions
        database["traffic_predictions"].create_index(
            [("camera_id", ASCENDING), ("target_time", DESCENDING)]
        )
        database["traffic_predictions"].create_index(
            [("junction_id", ASCENDING), ("target_time", DESCENDING)]
        )

        # 6. accident_incidents
        database["accident_incidents"].create_index([("incident_id", ASCENDING)], unique=True)
        database["accident_incidents"].create_index(
            [("location", GEOSPHERE)],
            partialFilterExpression={"location.type": "Point"},
        )
        database["accident_incidents"].create_index(
            [("verification_status", ASCENDING), ("detection_timestamp", DESCENDING)]
        )
        database["accident_incidents"].create_index(
            [
                ("camera_id", ASCENDING),
                ("incident_type", ASCENDING),
                ("detection_timestamp", DESCENDING),
            ]
        )
        database["accident_incidents"].create_index(
            [("dedup_key", ASCENDING)],
            unique=True,
            sparse=True,
        )

        # 7. routes
        database["routes"].create_index(
            [("origin", ASCENDING), ("destination", ASCENDING), ("created_at", DESCENDING)]
        )
        database["routes"].create_index([("origin_location", GEOSPHERE)], sparse=True)
        database["routes"].create_index([("destination_location", GEOSPHERE)], sparse=True)

        # 8. emergency_events
        database["emergency_events"].create_index(
            [("event_id", ASCENDING)], unique=True, sparse=True
        )
        database["emergency_events"].create_index(
            [("incident_id", ASCENDING), ("created_at", DESCENDING)]
        )
        database["emergency_events"].create_index([("response_status", ASCENDING)])
        database["emergency_events"].create_index([("notification_status", ASCENDING)])

        # 9. notifications
        database["notifications"].create_index(
            [("recipient_id", ASCENDING), ("is_read", ASCENDING), ("created_at", DESCENDING)]
        )
        database["notifications"].create_index([("incident_id", ASCENDING)], sparse=True)
        database["notifications"].create_index([("severity", ASCENDING)])

        # 10. audit_logs
        database["audit_logs"].create_index(
            [("actor_id", ASCENDING), ("created_at", DESCENDING)]
        )
        database["audit_logs"].create_index(
            [("resource_type", ASCENDING), ("resource_id", ASCENDING)]
        )
        database["audit_logs"].create_index([("action", ASCENDING)])

        # Legacy collections retained for backward compatibility with existing endpoints/tests
        database["traffic_occupancy"].create_index(
            [("camera_id", ASCENDING), ("timestamp", DESCENDING)]
        )
        database["traffic_records"].create_index(
            [("junction_id", ASCENDING), ("timestamp", DESCENDING)]
        )
        database["traffic_records"].create_index([("congestion_level", ASCENDING)])
        database["prediction_records"].create_index(
            [("junction_id", ASCENDING), ("target_time", DESCENDING)]
        )
        database["accidents"].create_index([("incident_id", ASCENDING)], unique=True)
        database["accidents"].create_index(
            [("status", ASCENDING), ("created_at", DESCENDING)]
        )
        database["accidents"].create_index([("camera_id", ASCENDING)])
        database["emergency_records"].create_index([("emergency_id", ASCENDING)], unique=True)
        database["emergency_records"].create_index([("incident_id", ASCENDING)])
        database["emergency_records"].create_index([("status", ASCENDING)])

        logger.info("MongoDB indexes ensured for database '%s'", database.name)
    except (ConnectionFailure, ServerSelectionTimeoutError) as exc:
        logger.error("MongoDB unavailable while ensuring indexes (%s)", type(exc).__name__)
        raise DatabaseUnavailableException(
            "Database unavailable while ensuring indexes"
        ) from exc
    except PyMongoError as exc:
        logger.error("MongoDB error while ensuring indexes (%s)", type(exc).__name__)
        raise DatabaseUnavailableException(
            "Failed to ensure MongoDB indexes"
        ) from exc
