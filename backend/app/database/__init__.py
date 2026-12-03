"""Database package exposing MongoDB client, schemas, initialization, and index helpers."""

from typing import Any

from app.database.mongodb import (
    close_client,
    ensure_indexes,
    get_client,
    get_database,
    get_db,
    ping_database,
    redact_mongodb_uri,
)
from app.database.schemas import (
    COLLECTION_VALIDATORS,
    GEOJSON_POINT_SCHEMA,
    TARGET_COLLECTIONS,
    get_all_validators,
    get_validator,
)

__all__ = [
    "COLLECTION_VALIDATORS",
    "GEOJSON_POINT_SCHEMA",
    "TARGET_COLLECTIONS",
    "close_client",
    "ensure_indexes",
    "get_all_validators",
    "get_client",
    "get_database",
    "get_db",
    "get_validator",
    "init_database",
    "ping_database",
    "redact_mongodb_uri",
]


def __getattr__(name: str) -> Any:
    """Lazily expose init_database so `python -m app.database.init_db` emits no RuntimeWarning."""
    if name == "init_database":
        from app.database.init_db import init_database

        return init_database
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
