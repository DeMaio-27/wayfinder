# Provider adapters and operating notes

## Current development stack

| Capability | Adapter | Upstream |
|---|---|---|
| Forward geocoding | `NominatimGeocoder` | Nominatim |
| Route and matrix | `ValhallaRouter` | Valhalla |
| Reachable areas | `ValhallaRouter.isochrone` | Valhalla |
| POI discovery | `OverpassPlaces` | Overpass API (VK Maps instance) |

The interfaces live in `backend/app/providers/base.py`; concrete adapters live in `backend/app/providers/osm.py`. The service layer consumes interfaces rather than vendor-specific response formats. Provider base URLs and the application User-Agent are configured in the backend environment.

## Important limits

- The public Nominatim endpoint is not an autocomplete API. This application geocodes only after a user submits an action, serializes requests, caches repeated queries in-process and sends an identifying User-Agent. Its public service policy sets an absolute maximum of one request per second and asks apps to be able to switch providers. For a real public launch, use a contracted geocoder or operate an appropriately provisioned instance.
- The configured Overpass endpoint is a public community service. It returned valid JSON during manual development testing, but shared instances can still be overloaded, rate-limited or unavailable. The adapter retries transient HTTP 429/502/503/504 responses and connection timeouts up to three attempts with exponential backoff. Keep queries bounded; for scale, use a commercial POI service or host an appropriately sized OSM-derived data service.
- The FOSSGIS Valhalla demo service is for fair use and may be rate-limited. Its maintainers ask public apps to identify themselves with an `X-Client-Id` header. Use a self-hosted Valhalla deployment or contracted routing provider before production.
- OpenStreetMap data is community-maintained. POI coverage, addresses and opening hours vary by place and may be incomplete.
- Valhalla estimates are not a promise of live traffic. The UI explicitly avoids claiming live traffic. Scheduled departure support depends on the configured Valhalla graph and traffic/time-dependent data; treat it as an estimate.
- MapLibre is only the map renderer. The current demo style is not a production basemap service.

## Production checklist

1. Select contracted/self-hosted geocoding, routing, isochrone and POI services after comparing Italian coverage, traffic, scheduled departures, rate limits, pricing and licensing.
2. Keep API credentials on the backend and rotate them outside source control.
3. Add a shared cache (for example Redis), request budgets, provider health checks, circuit breakers and observability.
4. Review ODbL attribution and any database/derived-data obligations for the chosen data sources.
5. Configure a production CORS allowlist and an application-specific provider User-Agent/Client ID.
6. Add integration tests against a controlled provider environment before enabling public traffic.
