# Technical decisions

## Initial stack

- Frontend: React, TypeScript, Vite.
- Map rendering: MapLibre GL JS via react-map-gl.
- Backend: Python + FastAPI.
- Planned spatial persistence: PostgreSQL + PostGIS (not required for the first UI slice).

## Provider boundary

Do not couple domain logic directly to a single map/routing/places vendor. Introduce narrow backend interfaces for:
- geocoding;
- routes and route matrices;
- isochrones;
- places/POI search;
- traffic-aware departure estimates.

Keep credentials on the server. The frontend calls our API, not vendor APIs using private keys.

## Map rendering vs. map data

MapLibre is the rendering library, not a basemap, geocoder, routing engine, POI catalogue or traffic service. Choose and configure those providers separately. The current public demo map style is for local development only.

## Provider selection gate

Before adopting a production provider, compare:
- coverage and routing quality in Italy;
- live traffic and future departure support;
- isochrone and matrix availability;
- POI category coverage;
- rate limits, pricing and free-tier constraints;
- attribution, caching, storage and display licensing.

## Honest data semantics

The UI must distinguish demo content, provider estimates, live-traffic estimates and scheduled forecasts. Missing/unknown data should remain unknown, not be fabricated.
