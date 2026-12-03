from typing import Protocol

from app.schemas import Coordinate, GeocodeResult, PlaceResult, RouteLeg


class Geocoder(Protocol):
    async def geocode(self, query: str) -> list[GeocodeResult]: ...


class Router(Protocol):
    async def route(
        self, origin: Coordinate, destination: Coordinate, *,
        departure: str | None = None, avoid_tolls: bool = False,
    ) -> RouteLeg: ...

    async def matrix(
        self, origin: Coordinate, destinations: list[Coordinate], *,
        departure: str | None = None,
    ) -> list[tuple[float, float]]: ...

    async def matrix_to(
        self, origins: list[Coordinate], destination: Coordinate, *,
        departure: str | None = None,
    ) -> list[tuple[float, float]]: ...

    async def isochrone(
        self, origin: Coordinate, contours_minutes: list[int], *,
        departure: str | None = None,
    ) -> dict: ...


class PlaceProvider(Protocol):
    async def search(self, origin: Coordinate, categories: list[str], radius_m: int) -> list[PlaceResult]: ...
