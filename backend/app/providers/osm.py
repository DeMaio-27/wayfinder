import asyncio
from typing import Any

import httpx
import polyline

from app.config import Settings
from app.schemas import Coordinate, GeocodeResult, PlaceResult, RouteLeg


class ProviderError(RuntimeError):
    """Raised when an upstream geographic data provider fails."""


class NominatimGeocoder:
    def __init__(self, client: httpx.AsyncClient, settings: Settings):
        self.client = client
        self.settings = settings
        self._lock = asyncio.Lock()
        self._last_request = 0.0
        self._cache: dict[str, list[GeocodeResult]] = {}

    async def geocode(self, query: str) -> list[GeocodeResult]:
        key = query.strip().casefold()
        if not key:
            return []
        if key in self._cache:
            return self._cache[key]
        # Nominatim's public instance requires no more than one request/second.
        async with self._lock:
            loop = asyncio.get_running_loop()
            wait = 1.05 - (loop.time() - self._last_request)
            if wait > 0:
                await asyncio.sleep(wait)
            try:
                response = await self.client.get(
                    f"{self.settings.geocoder_base_url.rstrip('/')}/search",
                    params={"q": query, "format": "jsonv2", "addressdetails": 1, "limit": 5},
                    headers={"User-Agent": self.settings.wayfinder_user_agent},
                )
                response.raise_for_status()
                results = [
                    GeocodeResult(
                        lat=float(item["lat"]), lon=float(item["lon"]),
                        label=item.get("display_name", query),
                        place_id=str(item.get("place_id", "")) or None,
                        category=item.get("type"),
                    )
                    for item in response.json()
                ]
            except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
                raise ProviderError("Geocoding provider is temporarily unavailable") from exc
            finally:
                # Failed requests count against the rate limit too.
                self._last_request = loop.time()
        if len(self._cache) >= 500:
            self._cache.pop(next(iter(self._cache)))
        self._cache[key] = results
        return results


class ValhallaRouter:
    def __init__(self, client: httpx.AsyncClient, settings: Settings):
        self.client = client
        self.settings = settings

    @staticmethod
    def _date_time(departure: str | None) -> dict[str, Any]:
        # Valhalla expects YYYY-MM-DDTHH:MM, without seconds or offset.
        return {"type": 1, "value": departure[:16]} if departure else {"type": 0}

    async def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            response = await self.client.post(
                f"{self.settings.router_base_url.rstrip('/')}/{path}",
                json=payload,
                headers={"X-Client-Id": "wayfinder"},
            )
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            raise ProviderError(f"Routing provider failed on {path}") from exc

    async def route(
        self, origin: Coordinate, destination: Coordinate, *,
        departure: str | None = None, avoid_tolls: bool = False,
    ) -> RouteLeg:
        payload: dict[str, Any] = {
            "locations": [
                {"lat": origin.lat, "lon": origin.lon},
                {"lat": destination.lat, "lon": destination.lon},
            ],
            "costing": "auto",
            "units": "kilometers",
            "date_time": self._date_time(departure),
        }
        if avoid_tolls:
            payload["costing_options"] = {"auto": {"exclude_tolls": True}}
        data = await self._post("route", payload)
        try:
            trip = data["trip"]
            summary = trip["summary"]
            coordinates = [[lon, lat] for lat, lon in polyline.decode(trip["legs"][0]["shape"], precision=6)]
            distance, duration = float(summary["length"]), float(summary["time"])
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ProviderError("Routing provider returned an invalid route") from exc
        return RouteLeg(
            distance_km=distance,
            duration_seconds=duration,
            geometry={"type": "LineString", "coordinates": coordinates},
            summary="Driving route",
        )

    async def matrix(
        self, origin: Coordinate, destinations: list[Coordinate], *,
        departure: str | None = None,
    ) -> list[tuple[float, float]]:
        if not destinations:
            return []
        payload = {
            "sources": [{"lat": origin.lat, "lon": origin.lon}],
            "targets": [{"lat": point.lat, "lon": point.lon} for point in destinations],
            "costing": "auto",
            "units": "kilometers",
            "date_time": self._date_time(departure),
        }
        data = await self._post("sources_to_targets", payload)
        try:
            return self._matrix_values(data["sources_to_targets"][0], len(destinations))
        except (KeyError, IndexError, TypeError, ValueError, AttributeError) as exc:
            raise ProviderError("Routing provider returned an invalid matrix") from exc

    @staticmethod
    def _matrix_values(items: list[dict[str, Any]], expected: int) -> list[tuple[float, float]]:
        """Convert Valhalla matrix cells to (seconds, km); unreachable cells become infinity."""
        if len(items) != expected:
            raise ValueError(f"expected {expected} matrix cells, got {len(items)}")
        results = []
        for item in items:
            if item.get("time") is None or item.get("distance") is None:
                results.append((float("inf"), float("inf")))
            else:
                results.append((float(item["time"]), float(item["distance"])))
        return results

    async def matrix_to(
        self, origins: list[Coordinate], destination: Coordinate, *,
        departure: str | None = None,
    ) -> list[tuple[float, float]]:
        if not origins:
            return []
        payload = {
            "sources": [{"lat": point.lat, "lon": point.lon} for point in origins],
            "targets": [{"lat": destination.lat, "lon": destination.lon}],
            "costing": "auto",
            "units": "kilometers",
            "date_time": self._date_time(departure),
        }
        data = await self._post("sources_to_targets", payload)
        try:
            return self._matrix_values([row[0] for row in data["sources_to_targets"]], len(origins))
        except (KeyError, IndexError, TypeError, ValueError, AttributeError) as exc:
            raise ProviderError("Routing provider returned an invalid matrix") from exc

    async def isochrone(
        self, origin: Coordinate, contours_minutes: list[int], *,
        departure: str | None = None,
    ) -> dict:
        payload = {
            "locations": [{"lat": origin.lat, "lon": origin.lon}],
            "costing": "auto",
            "polygons": True,
            "denoise": 0.2,
            "generalize": 50,
            "contours": [{"time": value} for value in sorted(set(contours_minutes))],
        }
        if departure:
            payload["date_time"] = self._date_time(departure)
        return await self._post("isochrone", payload)


CATEGORY_TAGS: dict[str, list[tuple[str, str]]] = {
    "supermarkets": [("shop", "supermarket")],
    "discount": [("shop", "discount")],
    "restaurants": [("amenity", "restaurant"), ("amenity", "cafe")],
    "fuel": [("amenity", "fuel")],
    "pharmacies": [("amenity", "pharmacy")],
    "parking": [("amenity", "parking")],
    "malls": [("shop", "mall")],
    "fastfood": [("amenity", "fast_food")],
    "ev": [("amenity", "charging_station")],
    "hospitals": [("amenity", "hospital")],
    "post": [("amenity", "post_office")],
    "banks": [("amenity", "bank")],
    "attractions": [("tourism", "attraction"), ("tourism", "museum"), ("historic", "monument")],
}


class OverpassPlaces:
    RETRYABLE_STATUS_CODES = {429, 502, 503, 504}
    MAX_ATTEMPTS = 3

    def __init__(self, client: httpx.AsyncClient, settings: Settings):
        self.client = client
        self.settings = settings

    async def search(self, origin: Coordinate, categories: list[str], radius_m: int) -> list[PlaceResult]:
        valid = [category for category in categories if category in CATEGORY_TAGS]
        if not valid:
            return []
        selectors = []
        for category in valid:
            for key, value in CATEGORY_TAGS[category]:
                selectors.extend([
                    f'node(around:{radius_m},{origin.lat},{origin.lon})["{key}"="{value}"];',
                    f'way(around:{radius_m},{origin.lat},{origin.lon})["{key}"="{value}"];',
                    f'relation(around:{radius_m},{origin.lat},{origin.lon})["{key}"="{value}"];',
                ])
        query = "[out:json][timeout:18];(" + "".join(selectors) + ");out center tags;"
        try:
            elements = None
            for attempt in range(self.MAX_ATTEMPTS):
                try:
                    response = await self.client.post(
                        self.settings.overpass_base_url,
                        data={"data": query},
                        headers={"User-Agent": self.settings.wayfinder_user_agent},
                    )
                except (httpx.TimeoutException, httpx.ConnectError):
                    if attempt == self.MAX_ATTEMPTS - 1:
                        raise
                    await asyncio.sleep(2 ** attempt)
                    continue

                if response.status_code in self.RETRYABLE_STATUS_CODES and attempt < self.MAX_ATTEMPTS - 1:
                    retry_after = response.headers.get("Retry-After")
                    try:
                        delay = float(retry_after) if retry_after else 2 ** attempt
                    except ValueError:
                        delay = 2 ** attempt
                    await asyncio.sleep(min(delay, 8))
                    continue

                response.raise_for_status()
                elements = response.json().get("elements", [])
                break

            if elements is None:
                raise ProviderError("Places provider is temporarily unavailable")
        except (httpx.HTTPError, ValueError) as exc:
            raise ProviderError("Places provider is temporarily unavailable") from exc

        results: list[PlaceResult] = []
        for element in elements:
            tags = element.get("tags", {})
            center = element.get("center", {})
            lat, lon = element.get("lat", center.get("lat")), element.get("lon", center.get("lon"))
            if lat is None or lon is None:
                continue
            category = next((
                item for item in valid
                if any(tags.get(key) == value for key, value in CATEGORY_TAGS[item])
            ), None)
            if category is None:
                continue
            name = tags.get("name") or tags.get("brand") or tags.get("operator")
            if not name:
                continue
            address_parts = [
                tags.get("addr:street"), tags.get("addr:housenumber"),
                tags.get("addr:postcode"), tags.get("addr:city"),
            ]
            try:
                place = PlaceResult(
                    lat=float(lat), lon=float(lon),
                    osm_type=element["type"], osm_id=int(element["id"]),
                    name=name, category=category,
                    address=" ".join(part for part in address_parts if part) or None,
                    distance_km=0, duration_seconds=0,
                    opening_hours=tags.get("opening_hours"),
                    tags={str(k): str(v) for k, v in tags.items()},
                )
            except (KeyError, TypeError, ValueError):
                # Skip a single malformed element instead of failing the whole search.
                continue
            results.append(place)
        return results
