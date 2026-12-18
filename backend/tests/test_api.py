import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.providers.osm import ProviderError
from app.services import WayfinderService
from tests.conftest import FakeGeocoder, FakePlaces, FakeRouter, make_place


class FailingRouter(FakeRouter):
    async def route(self, *args, **kwargs):
        raise ProviderError("Routing provider failed on route")


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        # Replace the real OSM-backed service created at startup with in-memory fakes.
        app.state.wayfinder = WayfinderService(
            FakeGeocoder(),
            FakeRouter(),
            FakePlaces([make_place("Farmacia", "pharmacies", 41.91, 12.50)]),
        )
        yield test_client


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok", "service": "wayfinder-api"}


def test_config_does_not_promise_live_traffic(client):
    assert client.get("/api/config").json()["traffic"] == "not_guaranteed"


def test_geocode(client):
    response = client.get("/api/geocode", params={"q": "Rome"})
    assert response.status_code == 200
    assert response.json()[0]["label"] == "Rome"


def test_geocode_rejects_a_too_short_query(client):
    assert client.get("/api/geocode", params={"q": "R"}).status_code == 422


def test_directions(client):
    response = client.post("/api/directions", json={"origin": "Rome", "destination": "Milan", "round_trip": True})
    assert response.status_code == 200
    body = response.json()
    assert body["return_leg"] is not None
    assert body["traffic_status"] == "provider_estimate"


def test_unknown_place_returns_404(client):
    response = client.post("/api/directions", json={"origin": "Atlantis", "destination": "Milan"})
    assert response.status_code == 404
    assert "Atlantis" in response.json()["detail"]


def test_provider_failure_returns_502(client):
    app.state.wayfinder = WayfinderService(FakeGeocoder(), FailingRouter(), FakePlaces())
    response = client.post("/api/directions", json={"origin": "Rome", "destination": "Milan"})
    assert response.status_code == 502


def test_isochrones(client):
    response = client.post("/api/isochrones", json={"origin": {"lat": 41.9, "lon": 12.5}, "contours_minutes": [15]})
    assert response.status_code == 200


@pytest.mark.parametrize("contours", [[], [0], [121], [10, 20, 30, 40, 50]])
def test_isochrones_validates_contours(client, contours):
    response = client.post("/api/isochrones", json={"origin": "Rome", "contours_minutes": contours})
    assert response.status_code == 422


def test_places_search(client):
    response = client.post("/api/places/search", json={"origin": "Rome", "categories": ["pharmacies"]})
    assert response.status_code == 200
    assert [place["name"] for place in response.json()] == ["Farmacia"]


def test_places_search_requires_a_category(client):
    response = client.post("/api/places/search", json={"origin": "Rome", "categories": []})
    assert response.status_code == 422
