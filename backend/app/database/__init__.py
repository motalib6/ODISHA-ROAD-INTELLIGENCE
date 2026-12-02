"""Database package exposing MongoDB client, dependency, and index helpers."""

from app.database.mongodb import close_client, ensure_indexes, get_client, get_database, get_db

__all__ = ["get_client", "get_database", "get_db", "close_client", "ensure_indexes"]
