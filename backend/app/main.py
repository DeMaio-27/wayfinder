from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.providers.osm import NominatimGeocoder, OverpassPlaces, ProviderError, ValhallaRouter
from app.schemas import IsochroneRequest, PlaceSearchRequest, RouteRequest
from app.services import WayfinderService

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    timeout = httpx.Timeout(settings.provider_timeout_seconds, connect=8.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        app.state.wayfinder = WayfinderService(
            NominatimGeocoder(client, settings),
            ValhallaRouter(client, settings),
            OverpassPlaces(client, settings),
        )
        yield


app = FastAPI(title=settings.app_name, version="0.2.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ProviderError)
async def provider_error_handler(_, exc: ProviderError):
    raise HTTPException(status_code=502, detail=str(exc))


@app.get("/api/health", tags=["system"])
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "wayfinder-api"}


@app.get("/api/config", tags=["system"])
async def public_config() -> dict[str, str]:
    return {
        "app_name": settings.app_name,
        "environment": settings.app_env,
        "providers": "OpenStreetMap/Nominatim, Valhalla, Overpass",
        "traffic": "not_guaranteed",
    }


@app.get("/api/geocode", tags=["geocoding"])
async def geocode(q: str = Query(min_length=2, max_length=200)):
    try:
        return await app.state.wayfinder.geocode(q)
    except ProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/isochrones", tags=["explore"])
async def isochrones(request: IsochroneRequest):
    try:
        return await app.state.wayfinder.isochrone(request)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/places/search", tags=["search"])
async def places_search(request: PlaceSearchRequest):
    try:
        return await app.state.wayfinder.search_places(request)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/directions", tags=["directions"])
async def directions(request: RouteRequest):
    try:
        return await app.state.wayfinder.directions(request)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
