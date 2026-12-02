"""PyMongo connection management, FastAPI dependency, and index initialization."""

from collections.abc import Generator

from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.database import Database

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_client: MongoClient | None = None


def get_client() -> MongoClient:
    """Return a singleton PyMongo MongoClient configured from settings."""
    global _client
    if _client is None:
        _client = MongoClient(settings.MONGODB_URI, serverSelectionTimeoutMS=5000)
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


def ensure_indexes(db: Database | None = None) -> None:
    """Create idempotent indexes across application collections."""
    database = db if db is not None else get_database()

    database["users"].create_index([("username", ASCENDING)], unique=True)
    database["users"].create_index([("email", ASCENDING)], unique=True, sparse=True)

    database["cameras"].create_index([("camera_id", ASCENDING)], unique=True)
    database["cameras"].create_index([("status", ASCENDING)])
    database["cameras"].create_index([("corridor", ASCENDING)])

    database["vehicle_detections"].create_index([("camera_id", ASCENDING), ("timestamp", DESCENDING)])
    database["vehicle_detections"].create_index([("vehicle_type", ASCENDING)])

    database["traffic_occupancy"].create_index([("camera_id", ASCENDING), ("timestamp", DESCENDING)])

    database["traffic_records"].create_index([("junction_id", ASCENDING), ("timestamp", DESCENDING)])
    database["traffic_records"].create_index([("congestion_level", ASCENDING)])

    database["prediction_records"].create_index([("junction_id", ASCENDING), ("target_time", DESCENDING)])

    database["accidents"].create_index([("incident_id", ASCENDING)], unique=True)
    database["accidents"].create_index([("status", ASCENDING), ("created_at", DESCENDING)])
    database["accidents"].create_index([("camera_id", ASCENDING)])

    database["routes"].create_index([("origin", ASCENDING), ("destination", ASCENDING), ("created_at", DESCENDING)])

    database["emergency_records"].create_index([("emergency_id", ASCENDING)], unique=True)
    database["emergency_records"].create_index([("incident_id", ASCENDING)])
    database["emergency_records"].create_index([("status", ASCENDING)])

    logger.info("MongoDB indexes ensured for database '%s'", database.name)
