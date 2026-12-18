"""Shared fixtures: in-memory providers so tests never call the public OSM services."""

import pytest

from app.schemas import Coordinate, GeocodeResult, PlaceResult, RouteLeg
from app.services import WayfinderService

ROME = Coordinate(lat=41.9028, lon=12.4964)
MILAN = Coordinate(lat=45.4642, lon=9.19)


@pytest.fixture
def anyio_backend():
    return "asyncio"


def make_place(name: str, category: str, lat: float, lon: float, osm_id: int = 1) -> PlaceResult:
    return PlaceResult(
        lat=lat, lon=lon, osm_type="node", osm_id=osm_id, name=name,
        category=category, distance_km=0, duration_seconds=0,
    )


class FakeGeocoder:
    def __init__(self, places: dict[str, Coordinate] | None = None):
        self.places = places or {"rome": ROME, "milan": MILAN}
        self.queries: list[str] = []

    async def geocode(self, query: str) -> list[GeocodeResult]:
        self.queries.append(query)
        point = self.places.get(query.strip().casefold())
        return [GeocodeResult(lat=point.lat, lon=point.lon, label=query)] if point else []


class FakeRouter:
    """Travel time grows with straight-line distance; `durations` overrides it per point."""

    def __init__(self, durations: dict[tuple[float, float], float] | None = None):
        self.durations = durations or {}
        self.routes: list[tuple[Coordinate, Coordinate, str | None]] = []
        self.isochrone_calls: list[list[int]] = []
        self.matrix_calls = 0

    def _seconds(self, a: Coordinate, b: Coordinate) -> float:
        for point in (a, b):
            if (point.lat, point.lon) in self.durations:
                return self.durations[(point.lat, point.lon)]
        return (abs(a.lat - b.lat) + abs(a.lon - b.lon)) * 1000

    async def route(self, origin, destination, *, departure=None, avoid_tolls=False) -> RouteLeg:
        self.routes.append((origin, destination, departure))
        seconds = self._seconds(origin, destination)
        return RouteLeg(
            distance_km=seconds / 60,
            duration_seconds=seconds,
            geometry={
                "type": "LineString",
                "coordinates": [[origin.lon, origin.lat], [destination.lon, destination.lat]],
            },
        )

    async def matrix(self, origin, destinations, *, departure=None):
        self.matrix_calls += 1
        return [(self._seconds(origin, point), self._seconds(origin, point) / 60) for point in destinations]

    async def matrix_to(self, origins, destination, *, departure=None):
        return [(self._seconds(point, destination), self._seconds(point, destination) / 60) for point in origins]

    async def isochrone(self, origin, contours_minutes, *, departure=None) -> dict:
        self.isochrone_calls.append(contours_minutes)
        return {"type": "FeatureCollection", "features": []}


class FakePlaces:
    def __init__(self, places: list[PlaceResult] | None = None):
        self.places = places or []
        self.calls: list[tuple[Coordinate, list[str], int]] = []

    async def search(self, origin, categories, radius_m):
        self.calls.append((origin, categories, radius_m))
        return [place.model_copy() for place in self.places if place.category in categories]


@pytest.fixture
def router() -> FakeRouter:
    return FakeRouter()


@pytest.fixture
def places() -> FakePlaces:
    return FakePlaces()


@pytest.fixture
def service(router, places) -> WayfinderService:
    return WayfinderService(FakeGeocoder(), router, places)
