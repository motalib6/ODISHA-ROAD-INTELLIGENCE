"""Shared Pydantic v2 schemas including GeoJSON Point validation."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class GeoJSONPoint(BaseModel):
    """RFC 7946 GeoJSON Point geometry ([longitude, latitude]) for MongoDB 2dsphere indexes."""

    model_config = ConfigDict(str_strip_whitespace=True)

    type: Literal["Point"] = "Point"
    coordinates: list[float] = Field(
        ...,
        min_length=2,
        max_length=2,
        description="[longitude, latitude] in WGS84 decimal degrees",
    )

    @field_validator("coordinates")
    @classmethod
    def validate_coordinates(cls, value: list[float]) -> list[float]:
        """Validate that coordinates are [longitude, latitude] within WGS84 bounds."""
        if len(value) != 2:
            raise ValueError("GeoJSON Point coordinates must be [longitude, latitude]")
        lon = float(value[0])
        lat = float(value[1])
        if not (-180.0 <= lon <= 180.0):
            raise ValueError(f"Longitude {lon} must be between -180 and 180")
        if not (-90.0 <= lat <= 90.0):
            raise ValueError(f"Latitude {lat} must be between -90 and 90")
        return [lon, lat]

    @property
    def longitude(self) -> float:
        """Return the longitude (first coordinate)."""
        return self.coordinates[0]

    @property
    def latitude(self) -> float:
        """Return the latitude (second coordinate)."""
        return self.coordinates[1]

    @classmethod
    def from_lat_lon(cls, latitude: float, longitude: float) -> "GeoJSONPoint":
        """Construct a GeoJSONPoint from (latitude, longitude)."""
        return cls(coordinates=[longitude, latitude])
