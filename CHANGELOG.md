# Changelog

## 1.1.0 – 2026-12-19

Final release. The project is complete and no longer under active development.

### Changed
- Frontend dependencies upgraded: Vite 8, @vitejs/plugin-react 6, TypeScript 7, MapLibre GL 6.
- Backend dependencies upgraded to their current versions (FastAPI, Uvicorn, httpx, pydantic-settings, polyline, pytest, respx, Ruff).
- GitHub Actions upgraded to v7.
- MapLibre GL is built into its own chunk again, cached separately from the app code.
- Automated dependency updates (Dependabot) removed.

### Fixed
- The map stayed blank with MapLibre GL 6: its rendering worker could not be found once Vite bundled the library. The worker URL is now set explicitly, in development and in the production build.

## 1.0.0 – 2026-12-18

First stable release of the MVP.

### Added
- Backend test suite (45 tests, no network): service logic with in-memory fake providers, OSM adapters with mocked HTTP responses (respx), API endpoints with FastAPI's test client.
- Ruff linting and pytest configuration in `backend/pyproject.toml`; development dependencies in `backend/requirements-dev.txt`.
- Docker images for the backend and frontend and a `docker-compose.yml` to run the whole app with one command.
- CI now runs Ruff and pytest on Python 3.11 and 3.12, installs the frontend from the lockfile (`npm ci`) and builds the Docker images.

### Fixed
- A malformed or incomplete route matrix from Valhalla returned a `500` error; it now raises a provider error (`502`) with a clear message.
- A single malformed Overpass element made the whole place search fail; it is now skipped.
- Place search no longer silently drops candidates if the route matrix has the wrong length (`zip(strict=True)`).
- Provider error handling, departure time format, nearest-first candidate selection and the map "Reset view" button (merged from the bug-fix review).

### Changed
- Full MIT license text restored.
- Version set to 1.0.0 for the API, the frontend and the default user agent.
