from datetime import datetime

import pytest

from app.schemas import Coordinate, IsochroneRequest, PlaceSearchRequest, RouteRequest
from tests.conftest import MILAN, ROME, FakePlaces, FakeRouter, make_place

pytestmark = pytest.mark.anyio


async def test_resolve_keeps_coordinates_and_geocodes_text(service):
    point = Coordinate(lat=1.0, lon=2.0)
    assert await service.resolve(point) is point
    assert await service.resolve("Rome") == ROME


async def test_resolve_unknown_place_raises_value_error(service):
    with pytest.raises(ValueError, match="No location found"):
        await service.resolve("Atlantis")


async def test_isochrone_caps_contours_at_60_minutes_and_removes_duplicates(service, router):
    await service.isochrone(IsochroneRequest(origin=ROME, contours_minutes=[90, 30, 60, 30]))
    assert router.isochrone_calls == [[30, 60]]


async def test_directions_one_way(service, router):
    response = await service.directions(RouteRequest(origin="rome", destination="milan"))
    assert response.return_leg is None
    assert response.total_duration_seconds == response.outbound.duration_seconds
    assert len(router.routes) == 1


async def test_directions_round_trip_calculates_the_return_leg_separately(service, router):
    departure = datetime(2026, 12, 18, 9, 30)
    response = await service.directions(
        RouteRequest(origin=ROME, destination=MILAN, round_trip=True, departure=departure)
    )
    assert response.return_leg is not None
    (out_from, out_to, out_departure), (back_from, back_to, back_departure) = router.routes
    assert (out_from, out_to) == (ROME, MILAN)
    assert (back_from, back_to) == (MILAN, ROME)
    # The departure time applies to the outbound leg only.
    assert out_departure == departure.isoformat()
    assert back_departure is None
    assert response.total_distance_km == pytest.approx(
        response.outbound.distance_km + response.return_leg.distance_km
    )


async def test_search_ranks_by_travel_time_and_drops_places_over_the_limit():
    near = make_place("Near", "pharmacies", 41.90, 12.50, osm_id=1)
    nearer = make_place("Nearer", "pharmacies", 41.91, 12.49, osm_id=2)
    too_far = make_place("Too far", "pharmacies", 41.95, 12.55, osm_id=3)
    router = FakeRouter(durations={
        (near.lat, near.lon): 600,
        (nearer.lat, nearer.lon): 300,
        (too_far.lat, too_far.lon): 3600,
    })
    from app.services import WayfinderService
    from tests.conftest import FakeGeocoder

    service = WayfinderService(FakeGeocoder(), router, FakePlaces([near, nearer, too_far]))
    results = await service.search_places(
        PlaceSearchRequest(origin=ROME, categories=["pharmacies"], max_minutes=30)
    )
    assert [place.name for place in results] == ["Nearer", "Near"]
    assert results[0].duration_seconds == 300


async def test_search_round_trip_adds_the_return_time(service, places):
    places.places = [make_place("Shop", "supermarkets", 41.91, 12.50)]
    one_way = await service.search_places(
        PlaceSearchRequest(origin=ROME, categories=["supermarkets"], max_minutes=60)
    )
    round_trip = await service.search_places(
        PlaceSearchRequest(origin=ROME, categories=["supermarkets"], max_minutes=60, round_trip=True)
    )
    assert round_trip[0].duration_seconds == pytest.approx(2 * one_way[0].duration_seconds)


async def test_search_interleaves_categories_so_a_dense_one_cannot_starve_the_others(service, places, router):
    dense = [make_place(f"Restaurant {i}", "restaurants", 41.90 + i / 10_000, 12.49, osm_id=i) for i in range(150)]
    places.places = [*dense, make_place("Pharmacy", "pharmacies", 41.93, 12.52, osm_id=999)]
    results = await service.search_places(
        PlaceSearchRequest(origin=ROME, categories=["restaurants", "pharmacies"], max_minutes=120)
    )
    assert "Pharmacy" in [place.name for place in results]
    assert sum(place.category == "restaurants" for place in results) == 10
    assert router.matrix_calls == 1


async def test_search_respects_limit_per_category(service, places):
    places.places = [make_place(f"Bank {i}", "banks", 41.90 + i / 1000, 12.50, osm_id=i) for i in range(8)]
    results = await service.search_places(
        PlaceSearchRequest(origin=ROME, categories=["banks"], max_minutes=120, limit_per_category=3)
    )
    assert len(results) == 3


async def test_search_radius_scales_with_time_but_stays_bounded(service, places):
    for minutes, expected in [(1, 5_000), (20, 17_000), (120, 50_000)]:
        await service.search_places(PlaceSearchRequest(origin=ROME, categories=["fuel"], max_minutes=minutes))
        assert places.calls[-1][2] == expected


async def test_search_with_no_candidates_returns_empty_list(service):
    assert await service.search_places(
        PlaceSearchRequest(origin=ROME, categories=["hospitals"], round_trip=True)
    ) == []
