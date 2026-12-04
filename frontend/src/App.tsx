import { useMemo, useRef, useState } from "react";
import Map, { Layer, Marker, NavigationControl, Source, type MapRef } from "react-map-gl/maplibre";
import { geocode, getDirections, getIsochrones, searchPlaces, type Coordinate, type Directions, type Place } from "./api";

type Mode = "explore" | "search" | "directions";
const categories = [
  ["supermarkets","Supermarkets","🛒"],["discount","Discount stores","🏷️"],["restaurants","Restaurants","🍽️"],
  ["fuel","Fuel stations","⛽"],["pharmacies","Pharmacies","💊"],["parking","Parking","🅿️"],
  ["malls","Shopping centres","🛍️"],["fastfood","Fast food","🍔"],["ev","EV charging","🔌"],
  ["hospitals","Hospitals","🏥"],["post","Post offices","📮"],["banks","Banks","🏦"],["attractions","Tourist attractions","📍"],
] as const;
const labels = Object.fromEntries(categories.map(([id,label]) => [id,label]));
const rome = {lat:41.9028,lon:12.4964};
const mins = (seconds:number) => Math.max(1,Math.round(seconds/60));
const km = (value:number) => value < 10 ? `${value.toFixed(1)} km` : `${Math.round(value)} km`;
const parseCoords = (value:string):Coordinate|null => {
  const match=value.trim().match(/^(-?\d+(?:\.\d+)?),\s*(-?\d+(?:\.\d+)?)$/);
  return match ? {lat:Number(match[1]),lon:Number(match[2])} : null;
};

export default function App() {
  const [mode,setMode]=useState<Mode>("explore");
  const [origin,setOrigin]=useState("Rome, Italy");
  const [originPoint,setOriginPoint]=useState<Coordinate>(rome);
  const [destination,setDestination]=useState("");
  const [destinationPoint,setDestinationPoint]=useState<Coordinate|null>(null);
  const [budget,setBudget]=useState(30);
  const [areaView,setAreaView]=useState<"bands"|"total">("bands");
  const [selected,setSelected]=useState<string[]>(["supermarkets","restaurants","pharmacies"]);
  const [visible,setVisible]=useState<string[]>(["supermarkets","restaurants","pharmacies"]);
  const [roundTrip,setRoundTrip]=useState(false);
  const [departure,setDeparture]=useState<"now"|"scheduled">("now");
  const [scheduledAt,setScheduledAt]=useState("");
  const [avoidTolls,setAvoidTolls]=useState(false);
  const [isochrone,setIsochrone]=useState<any>(null);
  const [places,setPlaces]=useState<Place[]>([]);
  const [selectedPlace,setSelectedPlace]=useState<Place|null>(null);
  const mapRef=useRef<MapRef|null>(null);
  const [directions,setDirections]=useState<Directions|null>(null);
  const [loading,setLoading]=useState(false);
  const [error,setError]=useState("");
  const [notice,setNotice]=useState("Ready · estimates from OpenStreetMap-based services");
  const departureValue=departure==="scheduled"&&scheduledAt?scheduledAt:undefined;
  const shownPlaces=useMemo(()=>places.filter(p=>visible.includes(p.category)),[places,visible]);

  async function resolveOrigin() {
    const point=parseCoords(origin);
    if(point){setOriginPoint(point);return point;}
    const found=await geocode(origin);
    if(!found.length)throw new Error("Starting point not found. Try a more precise address.");
    const resolved={lat:found[0].lat,lon:found[0].lon};setOriginPoint(resolved);return resolved;
  }
  async function run() {
    setLoading(true);setError("");
    try {
      const point=await resolveOrigin();
      if(mode==="explore"){
        setPlaces([]);setDirections(null);
        const exploreBudget=Math.min(budget,60);
        const contours=areaView==="bands"?Array.from(new Set([15,30,45,60].filter(v=>v<=exploreBudget).concat(exploreBudget).slice(-4))):[exploreBudget];
        const data=await getIsochrones({origin:point,contours_minutes:contours.length?contours:[exploreBudget],departure:departureValue});
        setIsochrone(data);setNotice(budget>60?"Reachable area shown up to 60 min · public provider limit":"Reachable area calculated · provider estimate, not live traffic");
      } else if(mode==="search"){
        if(!selected.length)throw new Error("Select at least one place category.");
        setIsochrone(null);setDirections(null);setSelectedPlace(null);
        const data=await searchPlaces({origin:point,categories:selected,max_minutes:budget,departure:departureValue,limit_per_category:10,round_trip:roundTrip});
        setPlaces(data);setVisible(selected);setNotice(`${data.length} places found · sorted by estimated driving time`);
      } else {
        if(!destination.trim())throw new Error("Enter a destination first.");
        setIsochrone(null);setPlaces([]);
        const data=await getDirections({origin:point,destination:destinationPoint??destination,departure:departureValue,round_trip:roundTrip,avoid_tolls:avoidTolls});
        setDirections(data);setNotice("Route calculated · no live traffic data is supplied by this provider");
      }
    } catch(e) {setError(e instanceof Error?e.message:"The request could not be completed.");}
    finally {setLoading(false);}
  }
  function locateMe(){
    if(!navigator.geolocation){setError("Geolocation is not available in this browser.");return;}
    navigator.geolocation.getCurrentPosition(({coords})=>{
      const p={lat:coords.latitude,lon:coords.longitude};setOriginPoint(p);setOrigin(`${p.lat.toFixed(5)}, ${p.lon.toFixed(5)}`);setError("");
    },()=>setError("Location permission was not granted."));
  }
  const routeData=directions?{type:"FeatureCollection",features:[
    {type:"Feature",properties:{leg:"outbound"},geometry:directions.outbound.geometry},
    ...(directions.return_leg?[{type:"Feature",properties:{leg:"return"},geometry:directions.return_leg.geometry}]:[])
  ]}:null;

  return <main className="app-shell">
    <header className="topbar"><a className="brand" href="#"><span className="brand-mark">W</span><span>wayfinder</span></a><div className="topbar-right"><span className="status-dot"/> OSM-backed · estimates, not live traffic</div></header>
    <section className="workspace">
      <aside className="sidebar">
        <div className="eyebrow">TIME-FIRST DISCOVERY</div><h1>Go where<br/><em>time takes you.</em></h1>
        <p className="intro">Explore reachable areas, find places by travel time, and compare journeys.</p>
        <nav className="mode-tabs">{(["explore","search","directions"] as Mode[]).map(item=><button key={item} className={mode===item?"mode-tab active":"mode-tab"} onClick={()=>setMode(item)}>{item==="explore"?"Explore":item==="search"?"Search":"Directions"}</button>)}</nav>
        <div className="field-block"><label htmlFor="origin">STARTING POINT</label><div className="input-with-action"><input id="origin" value={origin} onChange={e=>setOrigin(e.target.value)} placeholder="Enter a place or address"/><button className="icon-button" onClick={locateMe} title="Use my location">◎</button></div></div>
        {mode==="directions"&&<div className="field-block"><label htmlFor="destination">DESTINATION</label><input id="destination" value={destination} onChange={e=>{setDestination(e.target.value);setDestinationPoint(null);}} placeholder="Where do you want to go?"/></div>}
        {mode!=="directions"&&<div className="field-block"><div className="label-row"><label htmlFor="time-budget">TIME BUDGET</label><strong>{budget} min</strong></div><input id="time-budget" className="range" type="range" min="5" max="120" step="5" value={budget} onChange={e=>setBudget(Number(e.target.value))}/><div className="range-labels"><span>5 min</span><span>2 hours</span></div>{mode==="explore"&&budget>60&&<div className="small-note">Public routing provider currently supports reachable-area calculations up to 60 min. The map will show coverage up to 60 min.</div>}</div>}
        <div className="field-block"><label>DEPARTURE</label><div className="choice-row"><button className={departure==="now"?"choice active":"choice"} onClick={()=>setDeparture("now")}>↗ Leave now</button><button className={departure==="scheduled"?"choice active":"choice"} onClick={()=>setDeparture("scheduled")}>◷ Schedule</button></div>{departure==="scheduled"&&<input className="schedule-input" type="datetime-local" value={scheduledAt} onChange={e=>setScheduledAt(e.target.value)}/>}</div>
        {mode !== "explore" && <div className="field-block"><label>TRIP TYPE</label><div className="choice-row"><button className={!roundTrip?"choice active":"choice"} onClick={()=>setRoundTrip(false)}>One way</button><button className={roundTrip?"choice active":"choice"} onClick={()=>setRoundTrip(true)}>↔ Round trip</button></div></div>}
        {mode==="explore"&&<div className="field-block"><label>AREA DISPLAY</label><div className="choice-row"><button className={areaView==="bands"?"choice active":"choice"} onClick={()=>setAreaView("bands")}>Time bands</button><button className={areaView==="total"?"choice active":"choice"} onClick={()=>setAreaView("total")}>Total area</button></div></div>}
        {mode==="search"&&<div className="field-block category-block"><div className="label-row"><label>PLACE CATEGORIES</label><span className="muted">{selected.length} selected</span></div><div className="category-list">{categories.map(([id,label,icon])=><label className="category-option" key={id}><input type="checkbox" checked={selected.includes(id)} onChange={()=>setSelected(current=>current.includes(id)?current.filter(v=>v!==id):[...current,id])}/><span>{icon}</span><span>{label}</span></label>)}</div><div className="small-note">Maximum 10 results per category, ranked by route time.</div></div>}
        {mode==="directions"&&<label className="toggle-row"><input type="checkbox" checked={avoidTolls} onChange={e=>setAvoidTolls(e.target.checked)}/><span>Avoid toll roads (provider support)</span></label>}
        <button className="primary-button" onClick={run} disabled={loading}>{loading?"Calculating…":mode==="explore"?"Explore reachable area":mode==="search"?"Find places":"Calculate route"} <span>→</span></button>
        {error&&<p className="error-message" role="alert">{error}</p>}
        <p className="sidebar-footnote">{notice}. Community OSM endpoints are rate-limited and intended for development/testing.</p>
      </aside>
      <section className="map-panel" aria-label="Interactive map">
        <div className="map-topline"><div><span className="live-pill"><span/> CONNECTED</span><span className="map-caption">{mode==="explore"?"Reachable area":mode==="search"?"Places by travel time":"Route preview"}</span></div><button className="map-action" onClick={()=>{setOrigin("Rome, Italy");setOriginPoint(rome);mapRef.current?.flyTo({center:[rome.lon,rome.lat],zoom:11});setIsochrone(null);setPlaces([]);setDirections(null);}}>Reset view ↗</button></div>
        <Map ref={mapRef} key={`${originPoint.lat}-${originPoint.lon}`} initialViewState={{longitude:originPoint.lon,latitude:originPoint.lat,zoom:11}} mapStyle="https://tiles.openfreemap.org/styles/bright" style={{width:"100%",height:"100%"}}>
          <NavigationControl position="bottom-right"/>
          <Marker longitude={originPoint.lon} latitude={originPoint.lat} anchor="bottom"><div className="origin-marker"><span/></div></Marker>
          {isochrone&&<Source id="reachable-area" type="geojson" data={isochrone}><Layer id="isochrone-fill" type="fill" paint={{"fill-color":"#9ac65b","fill-opacity":0.22}}/><Layer id="isochrone-outline" type="line" paint={{"line-color":"#547c37","line-width":2,"line-opacity":0.85}}/></Source>}
          {routeData&&<Source id="route-line" type="geojson" data={routeData as any}><Layer id="route-casing" type="line" paint={{"line-color":"#f8f8e9","line-width":8}}/><Layer id="route-main" type="line" paint={{"line-color":"#4c7739","line-width":5}}/></Source>}
          {mode==="search"&&shownPlaces.map(p=><Marker key={`${p.osm_type}-${p.osm_id}`} longitude={p.lon} latitude={p.lat} anchor="bottom"><button type="button" aria-label={`Select ${p.name}`} className={selectedPlace?.osm_type===p.osm_type&&selectedPlace?.osm_id===p.osm_id?"place-marker selected":"place-marker"} onClick={()=>{setSelectedPlace(p);mapRef.current?.flyTo({center:[p.lon,p.lat],zoom:14,duration:900});}}><span>{mins(p.duration_seconds)}′</span></button></Marker>)}
        </Map>
        <div className="map-overlay map-overlay-top"><div className="overlay-heading">{mode==="explore"?"Reachable in":mode==="search"?"Visible categories":"Route estimate"}</div>
          {mode==="explore"?<div className="time-legend">{(areaView==="bands"?Array.from(new Set([15,30,45,60].filter(v=>v<=Math.min(budget,60)).concat(Math.min(budget,60)))):[Math.min(budget,60)]).map((v,i)=><div key={v}><i className={`legend-swatch swatch-${i}`}/>{v} min</div>)}</div>
          :mode==="search"?<div className="category-visibility">{selected.map(id=><label key={id}><input type="checkbox" checked={visible.includes(id)} onChange={()=>setVisible(current=>current.includes(id)?current.filter(v=>v!==id):[...current,id])}/>{labels[id]}</label>)}</div>
          :directions?<div className="route-stats"><strong>{mins(directions.total_duration_seconds)} min</strong><span>{km(directions.total_distance_km)}</span><small>Estimated · no live traffic</small></div>:<div className="overlay-result-count">Enter a destination to calculate</div>}
        </div>
        {mode==="search"&&places.length>0&&<div className="results-card"><div className="results-header"><strong>Places within {budget} min</strong><span>{places.length} RESULTS</span></div>{shownPlaces.map(p=><button type="button" className={selectedPlace?.osm_type===p.osm_type&&selectedPlace?.osm_id===p.osm_id?"result-row selected":"result-row"} key={`${p.osm_type}-${p.osm_id}`} onClick={()=>{setSelectedPlace(p);mapRef.current?.flyTo({center:[p.lon,p.lat],zoom:14,duration:900});}}><div className="result-icon">⌖</div><div className="result-main"><strong>{p.name}</strong><span>{labels[p.category]??p.category} · {p.opening_hours??p.address??km(p.distance_km)}</span></div><b>{mins(p.duration_seconds)} min</b></button>)}{selectedPlace&&shownPlaces.some(p=>p.osm_type===selectedPlace.osm_type&&p.osm_id===selectedPlace.osm_id)&&<div className="selected-place-details"><strong>{selectedPlace.name}</strong><span>{labels[selectedPlace.category]??selectedPlace.category}</span><span>{selectedPlace.address??"Address not available in OpenStreetMap"}</span><span>{km(selectedPlace.distance_km)} · {mins(selectedPlace.duration_seconds)} min estimated</span>{selectedPlace.opening_hours&&<span>Hours: {selectedPlace.opening_hours}</span>}<div className="selected-place-actions"><button type="button" className="get-directions-button" onClick={()=>{setDestination(selectedPlace.name);setDestinationPoint({lat:selectedPlace.lat,lon:selectedPlace.lon});setMode("directions");setDirections(null);setIsochrone(null);setError("");setNotice(`Destination selected · ${selectedPlace.name}`);}}>Get directions <span>→</span></button><button type="button" className="close-details-button" onClick={()=>setSelectedPlace(null)}>Close details</button></div></div>}{shownPlaces.length===0&&<p className="demo-disclaimer">No visible places. Turn on a category layer.</p>}<p className="demo-disclaimer">Coverage and opening hours depend on OpenStreetMap data.</p></div>}
        {mode==="directions"&&directions&&<div className="results-card"><div className="results-header"><strong>Journey summary</strong><span>VALHALLA</span></div><div className="result-row"><div className="result-icon">↗</div><div className="result-main"><strong>Outbound</strong><span>{km(directions.outbound.distance_km)}</span></div><b>{mins(directions.outbound.duration_seconds)} min</b></div>{directions.return_leg&&<div className="result-row"><div className="result-icon">↙</div><div className="result-main"><strong>Return</strong><span>{km(directions.return_leg.distance_km)}</span></div><b>{mins(directions.return_leg.duration_seconds)} min</b></div>}<p className="demo-disclaimer">Estimated route. No live traffic is supplied by this provider.</p></div>}
        <div className="map-bottom-note">© OpenFreeMap · © OpenStreetMap contributors</div>
      </section>
    </section>
  </main>;
}
