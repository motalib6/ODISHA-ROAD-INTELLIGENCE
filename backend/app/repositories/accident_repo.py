"""Repository for the `accident_incidents` collection with deduplication and geospatial queries."""

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

from pymongo import DESCENDING
from pymongo.database import Database

from app.core.exceptions import ConflictException
from app.models.domain import IncidentStatus
from app.repositories.base import BaseRepository, utc_now
from app.schemas.common import GeoJSONPoint


class AccidentIncidentRepository(BaseRepository):
    """Data access layer for `accident_incidents` documents."""

    collection_name = "accident_incidents"

    def __init__(self, db: Database) -> None:
        super().__init__(db, self.collection_name)

    def find_by_incident_id(self, incident_id: str) -> dict[str, Any] | None:
        """Fetch an accident incident by its unique `incident_id`."""
        return self.find_one({"incident_id": incident_id})

    def find_recent_duplicate(
        self,
        camera_id: str,
        incident_type: str,
        window_seconds: int = 300,
        reference_time: datetime | None = None,
    ) -> dict[str, Any] | None:
        """Check for an existing non-rejected incident for the same camera and type within `window_seconds`."""
        if window_seconds <= 0:
            return None
        ref = reference_time or utc_now()
        if ref.tzinfo is None:
            ref = ref.replace(tzinfo=timezone.utc)
        cutoff = ref - timedelta(seconds=window_seconds)
        query: dict[str, Any] = {
            "camera_id": camera_id,
            "incident_type": incident_type,
            "verification_status": {"$ne": IncidentStatus.REJECTED.value},
            "detection_timestamp": {"$gte": cutoff, "$lte": ref},
        }
        matches = self.find_many(query, sort=[("detection_timestamp", DESCENDING)], limit=1)
        return matches[0] if matches else None

    def create_incident(
        self,
        incident_doc: dict[str, Any],
        dedup_window_seconds: int = 300,
        raise_on_duplicate: bool = True,
    ) -> dict[str, Any]:
        """Insert an accident incident after checking for recent duplicates on the same camera."""
        doc = dict(incident_doc)
        now = utc_now()
        doc.setdefault("incident_id", f"INC-{uuid4().hex[:8].upper()}")
        doc.setdefault("detection_timestamp", now)
        doc.setdefault("verification_status", IncidentStatus.PENDING.value)

        camera_id = doc.get("camera_id", "")
        incident_type = doc.get("incident_type", "collision")
        existing = self.find_recent_duplicate(
            camera_id=camera_id,
            incident_type=incident_type,
            window_seconds=dedup_window_seconds,
            reference_time=doc["detection_timestamp"],
        )
        if existing is not None:
            if raise_on_duplicate:
                raise ConflictException(
                    message=(
                        f"Duplicate accident incident '{incident_type}' for camera '{camera_id}' "
                        f"within {dedup_window_seconds}s window"
                    ),
                    details={
                        "existing_incident_id": existing.get("incident_id"),
                        "camera_id": camera_id,
                        "incident_type": incident_type,
                    },
                )
            return existing

        return self.insert_one(doc)

    def find_near(
        self,
        lon: float,
        lat: float,
        max_distance_m: float = 5000.0,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """Find accident incidents within `max_distance_m` meters of `(lon, lat)`."""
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

    def update_verification(
        self,
        incident_id: str,
        verification_status: IncidentStatus | str,
        verified_by: str,
        rejection_reason: str | None = None,
    ) -> dict[str, Any] | None:
        """Update human verification status and metadata for an incident."""
        status_val = (
            verification_status.value
            if isinstance(verification_status, IncidentStatus)
            else str(verification_status)
        )
        updates: dict[str, Any] = {
            "verification_status": status_val,
            "verified_by": verified_by,
            "verification_timestamp": utc_now(),
        }
        if rejection_reason is not None:
            updates["rejection_reason"] = rejection_reason
        return self.update_one({"incident_id": incident_id}, updates)
