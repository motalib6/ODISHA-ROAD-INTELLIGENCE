"""Repository for the `cameras` collection with geospatial query support."""

from typing import Any

from pymongo import ASCENDING
from pymongo.database import Database

from app.repositories.base import BaseRepository
from app.schemas.common import GeoJSONPoint


class CameraRepository(BaseRepository):
    """Data access layer for `cameras` documents."""

    collection_name = "cameras"

    def __init__(self, db: Database) -> None:
        super().__init__(db, self.collection_name)

    def find_by_camera_id(self, camera_id: str) -> dict[str, Any] | None:
        """Fetch a camera by its unique `camera_id`."""
        return self.find_one({"camera_id": camera_id})

    def list_cameras(
        self,
        status: str | None = None,
        corridor: str | None = None,
        city: str | None = None,
        ai_enabled: bool | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """List cameras with optional operational filters."""
        query: dict[str, Any] = {}
        if status is not None:
            query["status"] = status
        if corridor is not None:
            query["$or"] = [{"location.corridor": corridor}, {"corridor": corridor}]
        if city is not None:
            query["location.city"] = city
        if ai_enabled is not None:
            query["ai_enabled"] = ai_enabled
        return self.find_many(query, sort=[("camera_id", ASCENDING)], skip=skip, limit=limit)

    def update_by_camera_id(
        self,
        camera_id: str,
        updates: dict[str, Any],
    ) -> dict[str, Any] | None:
        """Update a camera document identified by `camera_id`."""
        return self.update_one({"camera_id": camera_id}, updates)

    def find_near(
        self,
        lon: float,
        lat: float,
        max_distance_m: float = 5000.0,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """Find cameras within `max_distance_m` meters of `(lon, lat)` using a 2dsphere `$near` query."""
        point = GeoJSONPoint.from_lat_lon(latitude=lat, longitude=lon)
        query: dict[str, Any] = {
            "location": {
                "$near": {
                    "$geometry": point.model_dump(),
                    "$maxDistance": max(0.0, float(max_distance_m)),
                }
            }
        }
        return self.find_many(query, limit=limit)
