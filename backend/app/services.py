from datetime import datetime
from math import ceil

from app.providers.base import Geocoder, PlaceProvider, Router
from app.schemas import (
    Coordinate, GeocodeResult, IsochroneRequest, PlaceResult,
    PlaceSearchRequest, RouteRequest, RouteResponse,
)


class WayfinderService:
    def __init__(self, geocoder: Geocoder, router: Router, places: PlaceProvider):
        self.geocoder = geocoder
        self.router = router
        self.places = places

    async def resolve(self, value: str | Coordinate) -> Coordinate:
        if isinstance(value, Coordinate):
            return value
        results = await self.geocoder.geocode(value)
        if not results:
            raise ValueError(f"No location found for: {value}")
        return Coordinate(lat=results[0].lat, lon=results[0].lon)

    async def geocode(self, query: str) -> list[GeocodeResult]:
        return await self.geocoder.geocode(query)

    async def isochrone(self, request: IsochroneRequest) -> dict:
        origin = await self.resolve(request.origin)
        return await self.router.isochrone(
            origin, request.contours_minutes,
            departure=request.departure.isoformat() if request.departure else None,
        )

    async def directions(self, request: RouteRequest) -> RouteResponse:
        origin = await self.resolve(request.origin)
        destination = await self.resolve(request.destination)
        departure = request.departure.isoformat() if request.departure else None
        outbound = await self.router.route(
            origin, destination, departure=departure, avoid_tolls=request.avoid_tolls,
        )
        return_leg = None
        if request.round_trip:
            # Calculate the return independently: it is not assumed to equal outbound.
            return_leg = await self.router.route(
                destination, origin, departure=None, avoid_tolls=request.avoid_tolls,
            )
        total_distance = outbound.distance_km + (return_leg.distance_km if return_leg else 0)
        total_duration = outbound.duration_seconds + (return_leg.duration_seconds if return_leg else 0)
        return RouteResponse(
            outbound=outbound, return_leg=return_leg,
            total_distance_km=total_distance,
            total_duration_seconds=total_duration,
            departure=request.departure,
            traffic_status="provider_estimate",
        )

    async def search_places(self, request: PlaceSearchRequest) -> list[PlaceResult]:
        origin = await self.resolve(request.origin)
        # A generous candidate radius avoids filtering by straight-line distance.
        # Final inclusion and ranking use network travel time from the routing matrix.
        radius_m = min(50_000, max(5_000, request.max_minutes * 850))
        candidates = await self.places.search(origin, request.categories, radius_m)
        candidates = candidates[:100]
        matrix = await self.router.matrix(
            origin, [Coordinate(lat=item.lat, lon=item.lon) for item in candidates],
            departure=request.departure.isoformat() if request.departure else None,
        )
        ranked: dict[str, list[PlaceResult]] = {category: [] for category in request.categories}
        for place, (duration, distance) in zip(candidates, matrix):
            if duration == float("inf") or duration > request.max_minutes * 60:
                continue
            place.duration_seconds = duration
            place.distance_km = distance
            ranked.setdefault(place.category, []).append(place)
        output = []
        for category in request.categories:
            output.extend(sorted(
                ranked.get(category, []),
                key=lambda place: place.duration_seconds,
            )[:request.limit_per_category])
        return output
