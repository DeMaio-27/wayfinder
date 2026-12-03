# Wayfinder

**Find what fits your time.**

Wayfinder is a time-first geographic discovery and route-planning application. Instead of asking only "what is nearby?", it helps answer "what can I reach within the time I have?"

## MVP capabilities

- **Explore** reachable geographic areas by travel-time bands or a single maximum-time area.
- **Search** places by one or more categories, ranked by estimated travel time (up to 10 results per category).
- **Directions** between an origin and one or more destinations, with route and travel-time comparison.
- Immediate and scheduled departures, one-way and round-trip planning.
- Optional account and saved searches (planned).

## Repository layout

```text
backend/   FastAPI application and provider abstractions
frontend/  React + TypeScript + Vite client
docs/      Product and technical documentation
```

## Getting started

### Requirements

- Python 3.11+
- Node.js 20+
- npm

### Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

The API is available at http://127.0.0.1:8000. Interactive API docs: http://127.0.0.1:8000/docs.

### Frontend

In a second terminal:

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Vite prints the local development URL (normally http://localhost:5173).

## Current implementation status

The current app is connected to provider adapters:
- Geocoding: Nominatim
- Routing, route matrix and isochrones: Valhalla
- POI discovery: Overpass API
- Map rendering: MapLibre GL

These are community-operated OSM services for development and evaluation, not a production SLA. They do not provide Wayfinder with guaranteed live-traffic routing. Results are provider estimates, POI coverage is incomplete, and opening-hours data may be absent or stale. See [provider notes](docs/PROVIDERS.md).

Provider credentials belong in backend environment variables only. Never commit real API keys.

## Development principles

- Keep provider-specific code behind adapters.
- Treat travel time as the primary ranking metric.
- Label estimates and data freshness honestly.
- Do not claim POI coverage is exhaustive; it depends on provider coverage and licensing.
- Keep secrets out of the frontend bundle and Git history.

## License

MIT. See [LICENSE](LICENSE).
