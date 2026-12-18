"""Provider adapters tested against mocked HTTP responses (respx): no real network calls."""

import httpx
import polyline
import pytest
import respx

from app.config import Settings
from app.providers import osm
from app.providers.osm import NominatimGeocoder, OverpassPlaces, ProviderError, ValhallaRouter
from tests.conftest import MILAN, ROME

pytestmark = pytest.mark.anyio

SETTINGS = Settings(
    _env_file=None,
    geocoder_base_url="https://geo.test",
    router_base_url="https://route.test",
    overpass_base_url="https://places.test/api",
)


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    """Skip the rate-limit and retry waits so the tests run instantly."""

    async def instant(_seconds):
        return None

    monkeypatch.setattr(osm.asyncio, "sleep", instant)


@pytest.fixture
async def client():
    async with httpx.AsyncClient() as http_client:
        yield http_client


# --- Nominatim -------------------------------------------------------------


@respx.mock
async def test_geocode_parses_results_and_sends_the_user_agent(client):
    route = respx.get("https://geo.test/search").respond(json=[
        {"lat": "41.9", "lon": "12.5", "display_name": "Roma, Lazio", "place_id": 7, "type": "city"},
    ])
    results = await NominatimGeocoder(client, SETTINGS).geocode("Roma")
    assert results[0].label == "Roma, Lazio"
    assert results[0].place_id == "7"
    assert route.calls.last.request.headers["User-Agent"] == SETTINGS.wayfinder_user_agent


@respx.mock
async def test_geocode_caches_case_insensitive_queries(client):
    route = respx.get("https://geo.test/search").respond(json=[{"lat": "1", "lon": "2"}])
    geocoder = NominatimGeocoder(client, SETTINGS)
    await geocoder.geocode("Roma")
    await geocoder.geocode("  roma ")
    assert route.call_count == 1


@respx.mock
@pytest.mark.parametrize("response", [httpx.Response(500), httpx.Response(200, json=[{"lat": "x"}])])
async def test_geocode_errors_become_provider_errors(client, response):
    respx.get("https://geo.test/search").mock(return_value=response)
    with pytest.raises(ProviderError):
        await NominatimGeocoder(client, SETTINGS).geocode("Roma")


async def test_geocode_blank_query_makes_no_request(client):
    assert await NominatimGeocoder(client, SETTINGS).geocode("   ") == []


# --- Valhalla --------------------------------------------------------------


@pytest.mark.parametrize(("departure", "expected"), [
    (None, {"type": 0}),
    ("2026-12-18T09:30:00+01:00", {"type": 1, "value": "2026-12-18T09:30"}),
])
def test_date_time_format(departure, expected):
    assert ValhallaRouter._date_time(departure) == expected


@respx.mock
async def test_route_decodes_the_shape_into_geojson(client):
    shape = polyline.encode([(41.9, 12.5), (45.46, 9.19)], precision=6)
    route = respx.post("https://route.test/route").respond(json={
        "trip": {"summary": {"length": 574.2, "time": 20000}, "legs": [{"shape": shape}]},
    })
    leg = await ValhallaRouter(client, SETTINGS).route(ROME, MILAN, avoid_tolls=True)
    assert leg.distance_km == 574.2
    assert leg.geometry["coordinates"][0] == pytest.approx([12.5, 41.9])
    payload = route.calls.last.request.content.decode()
    assert '"exclude_tolls":true' in payload.replace(" ", "")


@respx.mock
async def test_route_with_an_invalid_body_raises_provider_error(client):
    respx.post("https://route.test/route").respond(json={"trip": {}})
    with pytest.raises(ProviderError, match="invalid route"):
        await ValhallaRouter(client, SETTINGS).route(ROME, MILAN)


@respx.mock
async def test_matrix_marks_unreachable_targets_as_infinite(client):
    respx.post("https://route.test/sources_to_targets").respond(json={
        "sources_to_targets": [[{"time": 600, "distance": 9.5}, {"time": None, "distance": None}]],
    })
    result = await ValhallaRouter(client, SETTINGS).matrix(ROME, [MILAN, MILAN])
    assert result == [(600.0, 9.5), (float("inf"), float("inf"))]


@respx.mock
async def test_matrix_to_reads_one_cell_per_source_row(client):
    respx.post("https://route.test/sources_to_targets").respond(json={
        "sources_to_targets": [[{"time": 60, "distance": 1}], [{"time": 120, "distance": 2}]],
    })
    result = await ValhallaRouter(client, SETTINGS).matrix_to([ROME, MILAN], ROME)
    assert result == [(60.0, 1.0), (120.0, 2.0)]


@respx.mock
@pytest.mark.parametrize("body", [
    {},
    {"sources_to_targets": []},
    {"sources_to_targets": [[{"time": 1, "distance": 1}]]},
])
async def test_matrix_with_a_malformed_or_short_body_raises_provider_error(client, body):
    respx.post("https://route.test/sources_to_targets").respond(json=body)
    with pytest.raises(ProviderError, match="invalid matrix"):
        await ValhallaRouter(client, SETTINGS).matrix(ROME, [MILAN, MILAN])


async def test_matrix_with_no_destinations_makes_no_request(client):
    assert await ValhallaRouter(client, SETTINGS).matrix(ROME, []) == []


@respx.mock
async def test_routing_http_error_raises_provider_error(client):
    respx.post("https://route.test/isochrone").respond(status_code=400)
    with pytest.raises(ProviderError, match="isochrone"):
        await ValhallaRouter(client, SETTINGS).isochrone(ROME, [15])


# --- Overpass --------------------------------------------------------------

ELEMENTS = {
    "elements": [
        {"type": "node", "id": 1, "lat": 41.9, "lon": 12.5,
         "tags": {"amenity": "pharmacy", "name": "Farmacia", "addr:street": "Via Roma", "addr:city": "Roma"}},
        {"type": "way", "id": 2, "center": {"lat": 41.8, "lon": 12.4},
         "tags": {"shop": "supermarket", "brand": "Conad"}},
        {"type": "node", "id": 3, "lat": 41.7, "lon": 12.3, "tags": {"amenity": "pharmacy"}},
        {"type": "node", "id": 4, "tags": {"amenity": "pharmacy", "name": "No position"}},
        {"type": "node", "id": "not-a-number", "lat": 41.7, "lon": 12.3,
         "tags": {"amenity": "pharmacy", "name": "Broken"}},
    ],
}


@respx.mock
async def test_places_parses_elements_and_skips_unusable_ones(client):
    respx.post("https://places.test/api").respond(json=ELEMENTS)
    results = await OverpassPlaces(client, SETTINGS).search(ROME, ["pharmacies", "supermarkets"], 5000)
    assert [(place.name, place.category) for place in results] == [
        ("Farmacia", "pharmacies"), ("Conad", "supermarkets"),
    ]
    assert results[0].address == "Via Roma Roma"
    assert results[1].lat == 41.8


async def test_places_unknown_categories_make_no_request(client):
    assert await OverpassPlaces(client, SETTINGS).search(ROME, ["unknown"], 5000) == []


@respx.mock
async def test_places_retries_on_a_temporary_error(client):
    route = respx.post("https://places.test/api").mock(side_effect=[
        httpx.Response(429, headers={"Retry-After": "1"}),
        httpx.Response(200, json=ELEMENTS),
    ])
    results = await OverpassPlaces(client, SETTINGS).search(ROME, ["pharmacies"], 5000)
    assert route.call_count == 2
    assert [place.name for place in results] == ["Farmacia"]


@respx.mock
async def test_places_gives_up_after_the_last_attempt(client):
    route = respx.post("https://places.test/api").respond(status_code=503)
    with pytest.raises(ProviderError):
        await OverpassPlaces(client, SETTINGS).search(ROME, ["pharmacies"], 5000)
    assert route.call_count == OverpassPlaces.MAX_ATTEMPTS
