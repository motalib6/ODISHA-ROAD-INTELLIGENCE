"""Repository for the `routes` collection."""

from typing import Any

from pymongo import DESCENDING
from pymongo.database import Database

from app.repositories.base import BaseRepository


class RouteRepository(BaseRepository):
    """Data access layer for `routes` documents."""

    collection_name = "routes"

    def __init__(self, db: Database) -> None:
        super().__init__(db, self.collection_name)

    def save_route(self, route_doc: dict[str, Any]) -> dict[str, Any]:
        """Persist a computed route plan document."""
        return self.insert_one(route_doc)

    def list_recent(
        self,
        origin: str | None = None,
        destination: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """List recent computed route plans with optional origin/destination filters."""
        query: dict[str, Any] = {}
        if origin is not None:
            query["origin"] = origin
        if destination is not None:
            query["destination"] = destination
        return self.find_many(query, sort=[("created_at", DESCENDING)], skip=skip, limit=limit)
