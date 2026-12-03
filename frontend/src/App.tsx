import { useMemo, useState } from "react";
import Map, { Marker, NavigationControl } from "react-map-gl/maplibre";

type Mode = "explore" | "search" | "directions";
type Category = { id: string; label: string; icon: string };

const categories: Category[] = [
  { id: "supermarkets", label: "Supermarkets", icon: "🛒" },
  { id: "discount", label: "Discount stores", icon: "🏷️" },
  { id: "restaurants", label: "Restaurants", icon: "🍽️" },
  { id: "fuel", label: "Fuel stations", icon: "⛽" },
  { id: "pharmacies", label: "Pharmacies", icon: "💊" },
  { id: "parking", label: "Parking", icon: "🅿️" },
  { id: "malls", label: "Shopping centres", icon: "🛍️" },
  { id: "fastfood", label: "Fast food", icon: "🍔" },
  { id: "ev", label: "EV charging", icon: "🔌" },
  { id: "hospitals", label: "Hospitals", icon: "🏥" },
  { id: "post", label: "Post offices", icon: "📮" },
  { id: "banks", label: "Banks", icon: "🏦" },
  { id: "attractions", label: "Tourist attractions", icon: "📍" },
];

const demoPlaces = [
  { name: "Central Market", category: "Supermarkets", minutes: 8, distance: "2.1 km", x: 12.496, y: 41.902 },
  { name: "Riverside Pharmacy", category: "Pharmacies", minutes: 13, distance: "3.7 km", x: 12.505, y: 41.91 },
  { name: "Trattoria Verde", category: "Restaurants", minutes: 17, distance: "5.2 km", x: 12.48, y: 41.895 },
];

function App() {
  const [mode, setMode] = useState<Mode>("explore");
  const [origin, setOrigin] = useState("Rome, Italy");
  const [minutes, setMinutes] = useState(30);
  const [areaView, setAreaView] = useState<"bands" | "total">("bands");
  const [selected, setSelected] = useState<string[]>(["supermarkets", "restaurants", "pharmacies"]);
  const [visible, setVisible] = useState<string[]>(["supermarkets", "restaurants", "pharmacies"]);
  const [roundTrip, setRoundTrip] = useState(false);
  const [departure, setDeparture] = useState<"now" | "scheduled">("now");
  const [destination, setDestination] = useState("");
  const [avoidTolls, setAvoidTolls] = useState(false);

  const shownPlaces = useMemo(
    () => demoPlaces.filter((place) => visible.includes(
      categories.find((category) => category.label === place.category)?.id ?? "",
    )),
    [visible],
  );

  const toggle = (id: string) => {
    setSelected((current) => current.includes(id) ? current.filter((item) => item !== id) : [...current, id]);
  };

  const locateMe = () => {
    if (!navigator.geolocation) {
      window.alert("Geolocation is not available in this browser.");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => setOrigin(`${coords.latitude.toFixed(5)}, ${coords.longitude.toFixed(5)}`),
      () => window.alert("Location permission was not granted."),
    );
  };

  return (
    <main className="app-shell">
      <header className="topbar">
        <a className="brand" href="#" aria-label="Wayfinder home"><span className="brand-mark">W</span><span>wayfinder</span></a>
        <div className="topbar-right"><span className="status-dot" /> Prototype · data not live</div>
      </header>

      <section className="workspace">
        <aside className="sidebar">
          <div className="eyebrow">TIME-FIRST DISCOVERY</div>
          <h1>Go where<br /><em>time takes you.</em></h1>
          <p className="intro">Explore your reachable world, discover places nearby in time, and compare journeys.</p>

          <nav className="mode-tabs" aria-label="Wayfinder modes">
            {(["explore", "search", "directions"] as Mode[]).map((item) => (
              <button key={item} className={mode === item ? "mode-tab active" : "mode-tab"} onClick={() => setMode(item)}>
                {item === "explore" ? "Explore" : item === "search" ? "Search" : "Directions"}
              </button>
            ))}
          </nav>

          <div className="field-block">
            <label htmlFor="origin">STARTING POINT</label>
            <div className="input-with-action">
              <input id="origin" value={origin} onChange={(event) => setOrigin(event.target.value)} placeholder="Enter a place or address" />
              <button className="icon-button" onClick={locateMe} title="Use my location" aria-label="Use my location">◎</button>
            </div>
          </div>

          {mode === "directions" && (
            <div className="field-block">
              <label htmlFor="destination">DESTINATION</label>
              <input id="destination" value={destination} onChange={(event) => setDestination(event.target.value)} placeholder="Where do you want to go?" />
            </div>
          )}

          <div className="field-block">
            <div className="label-row"><label htmlFor="time-budget">TIME BUDGET</label><strong>{minutes} min</strong></div>
            <input id="time-budget" className="range" type="range" min="5" max="120" step="5" value={minutes} onChange={(event) => setMinutes(Number(event.target.value))} />
            <div className="range-labels"><span>5 min</span><span>2 hours</span></div>
          </div>

          <div className="field-block">
            <label>DEPARTURE</label>
            <div className="choice-row">
              <button className={departure === "now" ? "choice active" : "choice"} onClick={() => setDeparture("now")}>↗ Leave now</button>
              <button className={departure === "scheduled" ? "choice active" : "choice"} onClick={() => setDeparture("scheduled")}>◷ Schedule</button>
            </div>
            {departure === "scheduled" && <input className="schedule-input" type="datetime-local" aria-label="Scheduled departure" />}
          </div>

          <div className="field-block">
            <label>TRIP TYPE</label>
            <div className="choice-row">
              <button className={!roundTrip ? "choice active" : "choice"} onClick={() => setRoundTrip(false)}>One way</button>
              <button className={roundTrip ? "choice active" : "choice"} onClick={() => setRoundTrip(true)}>↔ Round trip</button>
            </div>
          </div>

          {mode === "explore" && (
            <div className="field-block">
              <label>AREA DISPLAY</label>
              <div className="choice-row">
                <button className={areaView === "bands" ? "choice active" : "choice"} onClick={() => setAreaView("bands")}>Time bands</button>
                <button className={areaView === "total" ? "choice active" : "choice"} onClick={() => setAreaView("total")}>Total area</button>
              </div>
            </div>
          )}

          {mode === "search" && (
            <div className="field-block category-block">
              <div className="label-row"><label>PLACE CATEGORIES</label><span className="muted">{selected.length} selected</span></div>
              <div className="category-list">
                {categories.map((category) => (
                  <label className="category-option" key={category.id}>
                    <input type="checkbox" checked={selected.includes(category.id)} onChange={() => toggle(category.id)} />
                    <span>{category.icon}</span><span>{category.label}</span>
                  </label>
                ))}
              </div>
              <div className="small-note">Up to 10 results per category, sorted by travel time.</div>
            </div>
          )}

          {mode === "directions" && (
            <label className="toggle-row"><input type="checkbox" checked={avoidTolls} onChange={(event) => setAvoidTolls(event.target.checked)} /><span>Avoid toll roads (when supported)</span></label>
          )}

          <button className="primary-button" onClick={() => mode === "search" ? setVisible(selected) : undefined}>
            {mode === "explore" ? "Explore reachable area" : mode === "search" ? "Find places" : "Compare journeys"} <span>→</span>
          </button>
          <p className="sidebar-footnote">Wayfinder is in early development. Routes, travel times and place data are not connected yet.</p>
        </aside>

        <section className="map-panel" aria-label="Map preview">
          <div className="map-topline">
            <div><span className="live-pill"><span /> DEMO MAP</span><span className="map-caption"> {mode === "explore" ? "Reachable area preview" : mode === "search" ? "Places around your origin" : "Journey comparison preview"}</span></div>
            <button className="map-action" onClick={() => setOrigin("Rome, Italy")}>Reset view ↗</button>
          </div>
          <Map
            initialViewState={{ longitude: 12.4964, latitude: 41.9028, zoom: 11 }}
            mapStyle="https://demotiles.maplibre.org/style.json"
            map attributionControl={true}
            style={{ width: "100%", height: "100%" }}
          >
            <NavigationControl position="bottom-right" />
            <Marker longitude={12.4964} latitude={41.9028} anchor="bottom">
              <div className="origin-marker"><span /></div>
            </Marker>
            {mode === "search" && shownPlaces.map((place) => (
              <Marker key={place.name} longitude={place.x} latitude={place.y} anchor="bottom">
                <div className="place-marker"><span>{place.minutes}′</span></div>
              </Marker>
            ))}
          </Map>

          <div className="map-overlay map-overlay-top">
            <div className="overlay-heading">{mode === "explore" ? "Reachable in" : mode === "search" ? "Example places" : "Journey options"}</div>
            {mode === "explore" ? (
              <div className="time-legend">
                {(areaView === "bands" ? [15, 30, 45, 60] : [minutes]).map((value, index) => <div key={value}><i className={`legend-swatch swatch-${index}`} />{value} min</div>)}
              </div>
            ) : mode === "search" ? (
              <div className="overlay-result-count">{shownPlaces.length} illustrative places</div>
            ) : <div className="overlay-result-count">Add a destination to begin</div>}
          </div>

          {mode === "search" && (
            <div className="results-card">
              <div className="results-header"><strong>Suggested places</strong><span>DEMO DATA</span></div>
              {shownPlaces.map((place) => (
                <div className="result-row" key={place.name}>
                  <div className="result-icon">⌖</div><div className="result-main"><strong>{place.name}</strong><span>{place.category} · {place.distance}</span></div><b>{place.minutes} min</b>
                </div>
              ))}
              <p className="demo-disclaimer">Illustrative examples only — not real search results.</p>
            </div>
          )}

          <div className="map-bottom-note">Map tiles © OpenStreetMap contributors · Demo style</div>
        </section>
      </section>
    </main>
  );
}

export default App;
