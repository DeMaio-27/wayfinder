# Product specification — Wayfinder

## Product concept

Wayfinder is a time-first geographic discovery and route-planning tool. Its central question is: **what places or destinations can I reach within a given travel-time budget?**

This document distinguishes the current implementation from planned product direction.

## Implemented MVP

### Explore

- Input: origin, departure choice and maximum travel-time budget.
- Display: reachable geographic area only; no POI markers.
- Two representations: cumulative area or travel-time bands.
- Current public Valhalla endpoint supports Explore contours up to 60 minutes; the application caps larger requests to that limit.
- Results are provider-generated estimates, not guaranteed traffic-aware travel times.

### Search

- Input: origin, travel-time limit and one or more categories.
- Current categories: supermarkets, discount stores, restaurants, fuel stations, pharmacies, parking, shopping centres, fast food, EV charging, hospitals, post offices, banks and tourist attractions.
- Up to 10 results per selected category, ordered by estimated route time.
- Category layers can be toggled without repeating the search.
- Results can be selected from either the list or map markers.
- Place details include available name, category, estimated travel time, distance, address and opening-hours data.
- A selected place can be passed to Directions using its coordinates.
- Provider coverage is not exhaustive and varies by location.

### Directions

- Input: one origin and one destination.
- Displays route geometry, estimated duration and distance.
- Supports one-way and round-trip requests.
- Round trips are calculated as separate outbound and return legs.
- Supports the provider's avoid-tolls routing option.
- Does not currently compare multiple destinations.

## Shared controls

- Origin: typed place/address or browser geolocation.
- Departure: leave now or provide a scheduled departure.
- Trip type: one-way or round trip in Search and Directions.
- Opening-hours information is displayed when present in the source data; it is not a guaranteed open-at-arrival calculation.

## Planned capabilities

The following are product directions, not current implementation claims:

- Map-click origin selection.
- Multi-destination comparison in Directions.
- Traffic-aware routing with a provider that explicitly supports live traffic.
- Reliable opening-status evaluation at arrival time.
- User accounts and cloud-saved searches.
- Production-grade provider infrastructure and deployment.

## Time and routing rules

- Travel time is the primary ranking metric for Search.
- A result limit of 10 applies separately to each selected category.
- Round trips use separate outbound and return calculations; the return is not inferred by doubling the outbound duration.
- Missing provider data remains unknown rather than being fabricated.
- Traffic-aware claims must only be made after integrating and validating a traffic-capable provider.

## Current non-goals

- Turn-by-turn navigation.
- Guaranteed complete POI inventory.
- Guaranteed live-traffic or future traffic predictions.
- User authentication and cloud synchronization.
