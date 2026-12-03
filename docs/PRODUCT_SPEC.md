# Product specification — Wayfinder

## Product concept

Wayfinder is a time-first geographic discovery and route-planning tool. Its central question is: **what places or destinations can I reach within a time budget?**

## MVP experiences

### Explore
- Input: origin, departure choice, maximum travel-time budget.
- Display: reachable geographic area only; no POI markers.
- Two user-selectable representations: cumulative area or travel-time bands (for example 15, 30, 45, 60 minutes).
- Travel-time polygons depend on provider support and are not guaranteed to be exact.

### Search
- Input: origin, travel-time limit and one or more categories.
- Current category set: supermarkets, discount stores, restaurants, fuel stations, pharmacies, parking, shopping centres, fast food, EV charging, hospitals, post offices, banks and tourist attractions.
- Up to 10 results **per category**, sorted by travel time ascending.
- Category layers can be toggled without repeating the search.
- A place detail should show name, category, travel time, distance, address, opening hours when reliable, and a directions action.
- Provider coverage is not exhaustive and varies by location.

### Directions
- Input: origin and one or more destinations.
- Show route, duration and distance; alternatives when supported.
- Compare multiple destinations.
- Support one-way and round-trip requests.

## Shared controls

- Origin: typed address/place, device location, or map selection.
- Departure: depart now or scheduled departure.
- Trip: one-way or round trip.
- Routing preferences when supported: avoid highways, toll roads, etc.
- Opening status at arrival may be shown only when reliable opening-hours and arrival-time data are available.

## Time and routing rules

- Immediate departures may use live traffic when the provider supports it.
- Future departures must be labelled as forecasts/estimates and reflect provider limitations.
- Round trips must be evaluated as separate outbound and return legs under their respective conditions. Do not simply double the outbound duration or assume an equal split of the total budget.
- A result limit of 10 applies separately to each selected category.
- Sort place results by travel time, not straight-line distance.

## Explicit non-goals for the first thin slice

- User authentication and cloud sync.
- Turn-by-turn navigation.
- Guaranteed complete POI inventory.
- Claims of traffic-aware estimates before a traffic-capable provider is integrated.

## Acceptance criteria for the initial UI

- User can switch between Explore, Search and Directions.
- User can enter an origin and time budget.
- User can switch between cumulative-area and time-band Explore views.
- User can select multiple Search categories and toggle category visibility.
- UI clearly communicates that map and data are currently demonstrative.
