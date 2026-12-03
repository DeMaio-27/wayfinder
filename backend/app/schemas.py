from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class Coordinate(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)


class GeocodeResult(Coordinate):
    label: str
    place_id: str | None = None
    category: str | None = None


class RouteRequest(BaseModel):
    origin: str | Coordinate
    destination: str | Coordinate
    departure: datetime | None = None
    round_trip: bool = False
    avoid_tolls: bool = False


class RouteLeg(BaseModel):
    distance_km: float
    duration_seconds: float
    geometry: dict
    summary: str | None = None


class RouteResponse(BaseModel):
    outbound: RouteLeg
    return_leg: RouteLeg | None = None
    total_distance_km: float
    total_duration_seconds: float
    departure: datetime | None = None
    traffic_status: Literal["provider_estimate", "not_available"] = "provider_estimate"


class IsochroneRequest(BaseModel):
    origin: str | Coordinate
    contours_minutes: list[int] = Field(default_factory=lambda: [15, 30, 45, 60], min_length=1, max_length=4)
    departure: datetime | None = None

    @classmethod
    def validate_contours(cls, values):
        return values


class PlaceSearchRequest(BaseModel):
    origin: str | Coordinate
    categories: list[str] = Field(min_length=1, max_length=13)
    max_minutes: int = Field(default=30, ge=1, le=120)
    departure: datetime | None = None
    limit_per_category: int = Field(default=10, ge=1, le=10)
    round_trip: bool = False


class PlaceResult(Coordinate):
    osm_type: str
    osm_id: int
    name: str
    category: str
    address: str | None = None
    distance_km: float
    duration_seconds: float
    opening_hours: str | None = None
    tags: dict[str, str] = Field(default_factory=dict)
