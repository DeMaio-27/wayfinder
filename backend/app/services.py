from math import cos, radians

from app.providers.base import Geocoder, PlaceProvider, Router
from app.schemas import (
    Coordinate,
    GeocodeResult,
    IsochroneRequest,
    PlaceResult,
    PlaceSearchRequest,
    RouteRequest,
    RouteResponse,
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
        # The public Valhalla instance rejects contours above 60 minutes.
        # Keep the API resilient by limiting Explore coverage to its supported range.
        contours = sorted({min(value, 60) for value in request.contours_minutes})
        return await self.router.isochrone(
            origin, contours,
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
            # The return is calculated separately, not doubled from the outbound leg.
            return_leg = await self.router.route(
                destination, origin, departure=None, avoid_tolls=request.avoid_tolls,
            )
        return RouteResponse(
            outbound=outbound,
            return_leg=return_leg,
            total_distance_km=outbound.distance_km + (return_leg.distance_km if return_leg else 0),
            total_duration_seconds=outbound.duration_seconds + (return_leg.duration_seconds if return_leg else 0),
            departure=request.departure,
            traffic_status="provider_estimate",
        )

    async def search_places(self, request: PlaceSearchRequest) -> list[PlaceResult]:
        origin = await self.resolve(request.origin)
        radius_m = min(50_000, max(5_000, request.max_minutes * 850))
        raw_candidates = await self.places.search(origin, request.categories, radius_m)
        # Interleave categories before the matrix call so dense categories cannot
        # consume the entire candidate budget and starve the others.
        # Keep the nearest ones first (approximate straight-line distance).
        lon_scale = cos(radians(origin.lat))

        def proximity(place: PlaceResult) -> float:
            return (place.lat - origin.lat) ** 2 + ((place.lon - origin.lon) * lon_scale) ** 2

        buckets = {
            category: sorted(
                (place for place in raw_candidates if place.category == category),
                key=proximity,
            )
            for category in request.categories
        }
        candidates = []
        depth = 0
        while len(candidates) < 100:
            added = False
            for category in request.categories:
                if depth < len(buckets[category]):
                    candidates.append(buckets[category][depth])
                    added = True
                    if len(candidates) == 100:
                        break
            if not added:
                break
            depth += 1
        candidate_points = [Coordinate(lat=item.lat, lon=item.lon) for item in candidates]
        departure = request.departure.isoformat() if request.departure else None
        matrix = await self.router.matrix(origin, candidate_points, departure=departure)
        return_matrix = (
            await self.router.matrix_to(candidate_points, origin, departure=None)
            if request.round_trip else [(0.0, 0.0)] * len(candidates)
        )
        ranked: dict[str, list[PlaceResult]] = {category: [] for category in request.categories}
        for place, (duration, distance), (return_duration, return_distance) in zip(
            candidates, matrix, return_matrix, strict=True,
        ):
            total_duration = duration + return_duration
            total_distance = distance + return_distance
            if duration == float("inf") or return_duration == float("inf") or total_duration > request.max_minutes * 60:
                continue
            place.duration_seconds = total_duration
            place.distance_km = total_distance
            ranked.setdefault(place.category, []).append(place)
        output = []
        for category in request.categories:
            output.extend(sorted(
                ranked.get(category, []),
                key=lambda place: place.duration_seconds,
            )[:request.limit_per_category])
        return output
