# Wayfinder

**Find what fits your time.**

Wayfinder is a time-first geographic discovery and route-planning web application. Instead of asking only *“what is nearby?”*, it helps answer *“what can I reach within the time I have?”*

[![CI](https://github.com/DeMaio-27/wayfinder/actions/workflows/ci.yml/badge.svg)](https://github.com/DeMaio-27/wayfinder/actions/workflows/ci.yml)
[![release](https://img.shields.io/github/v/release/DeMaio-27/wayfinder)](https://github.com/DeMaio-27/wayfinder/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![status: complete](https://img.shields.io/badge/status-complete-blue)

> **Project status: complete.** Version 1.1 is the final release of this portfolio project. The MVP scope is fully implemented, tested and documented, and the project is no longer under active development. Issues and pull requests are not monitored.

## Application preview

<p align="center">
  <img src="docs/screenshots/explore.png" alt="Wayfinder Explore mode" width="32%" />
  <img src="docs/screenshots/search.png" alt="Wayfinder Search mode" width="32%" />
  <img src="docs/screenshots/directions.png" alt="Wayfinder Directions mode" width="32%" />
</p>
<p align="center">
  <em>Explore reachable areas · Search places by travel time · Plan directions</em>
</p>

## Overview

Wayfinder combines a map interface with travel-time calculations to support three workflows:

| Mode | What it does | Current status |
|---|---|---|
| **Explore** | Displays reachable geographic areas as travel-time bands or a cumulative area | Implemented; public isochrone provider currently limited to 60 minutes |
| **Search** | Finds nearby places across selected categories, ranks them by estimated route time and displays selectable map markers | Implemented; up to 10 results per category |
| **Directions** | Calculates a route between an origin and a destination, with one-way or round-trip summaries | Implemented; one destination per request |

The interface supports typed origins, browser geolocation, scheduled departure input, category visibility toggles and a Search-to-Directions workflow.

## Technology stack

- **Frontend:** React, TypeScript, Vite
- **Maps:** MapLibre GL JS, OpenFreeMap
- **Backend:** Python, FastAPI, Pydantic
- **Geocoding:** OpenStreetMap Nominatim
- **Routing and isochrones:** Valhalla
- **Points of interest:** Overpass API
- **Quality:** pytest, respx (mocked HTTP), Ruff
- **Automation:** GitHub Actions, Docker Compose

## Architecture

The frontend communicates with the FastAPI application. Provider-specific integrations are isolated behind backend interfaces, keeping the service layer independent from individual geographic data providers.

```mermaid
flowchart LR
    U[React + MapLibre UI] --> API[FastAPI]
    API --> S[Wayfinder service]
    S --> G[Geocoder interface]
    S --> R[Router interface]
    S --> P[Places interface]
    G --> N[Nominatim]
    R --> V[Valhalla]
    P --> O[Overpass API]
    U --> M[OpenFreeMap tiles]
```

## Getting started

### Quick start with Docker

With Docker installed, from the repository root:

```bash
docker compose up --build
```

Open [http://localhost:8080](http://localhost:8080) for the app and [http://localhost:8000/docs](http://localhost:8000/docs) for the API documentation. The public OpenStreetMap services ask clients to identify themselves: set `WAYFINDER_USER_AGENT` (for example `Wayfinder/1.1 (you@example.com)`) in your shell or in a `.env` file next to `docker-compose.yml`.

To run the backend and frontend without Docker, follow the steps below.

### Prerequisites

- Python 3.11 or later
- Node.js 20 or later
- npm

### 1. Start the backend

From the repository root:

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment:

```bash
# Windows PowerShell
.venv\Scripts\Activate.ps1

# Windows Command Prompt
.venv\Scripts\activate.bat

# macOS / Linux
source .venv/bin/activate
```

Install dependencies and configure environment variables:

```bash
pip install -r requirements.txt
```

Copy `backend/.env.example` to `backend/.env` and adjust values only if needed. Then run:

```bash
uvicorn app.main:app --reload
```

The API is available at [http://127.0.0.1:8000](http://127.0.0.1:8000). Interactive API documentation is available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

### 2. Start the frontend

Open a second terminal from the repository root:

```bash
cd frontend
npm install
```

Copy `frontend/.env.example` to `frontend/.env`, then run:

```bash
npm run dev
```

Open the local URL printed by Vite (normally [http://localhost:5173](http://localhost:5173)).

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Basic API health response |
| GET | `/api/config` | Public application/provider configuration |
| GET | `/api/geocode?q=...` | Forward geocoding |
| POST | `/api/isochrones` | Reachable-area polygons |
| POST | `/api/places/search` | Category-based place discovery |
| POST | `/api/directions` | Route calculation |

## Engineering highlights

- Provider adapter interfaces for geocoding, routing, route matrices, isochrones and POI search.
- Travel-time ranking based on route matrix results rather than straight-line distance.
- Separate outbound and return calculations for round trips.
- Bounded POI result counts and category interleaving before route-matrix evaluation.
- Nominatim request serialization and in-process caching to respect public endpoint usage limits.
- Retry handling for transient Overpass errors.
- Environment-based provider configuration and backend-only provider requests.
- 45 automated backend tests that never touch the network: the service layer runs on in-memory fake providers, the OSM adapters on mocked HTTP responses (success, malformed bodies, retries, rate limits) and the API through FastAPI's test client.
- Malformed provider responses become clean `502` errors instead of server crashes.
- CI on every push: Ruff and pytest on Python 3.11 and 3.12, a lockfile-based frontend build and a Docker image build.

## Running the tests

```bash
cd backend
pip install -r requirements-dev.txt
ruff check .
pytest
```

## Current limitations

Wayfinder is a portfolio project and development prototype, not a production navigation service.

- Public community provider instances may be rate-limited, unavailable or changed without notice.
- Routing results are provider estimates. **Live traffic is not guaranteed or currently provided.**
- Scheduled departure results depend on upstream provider capabilities and available time-dependent data.
- Explore is currently capped at 60 minutes by the configured public Valhalla instance.
- POI coverage, addresses and opening hours depend on OpenStreetMap data and may be incomplete.
- Directions currently handles one destination per request; multi-destination comparison is not implemented.
- Authentication, cloud-saved searches, end-to-end tests against the live providers and production deployment are not implemented.
- Routing is by car only.

See [provider notes](docs/PROVIDERS.md) for operational constraints and [technical decisions](docs/TECHNICAL_DECISIONS.md) for design rationale.

## Project documentation

- [Product specification](docs/PRODUCT_SPEC.md)
- [Provider adapters and limitations](docs/PROVIDERS.md)
- [Technical decisions](docs/TECHNICAL_DECISIONS.md)

## License

This project is released under the [MIT License](LICENSE).
