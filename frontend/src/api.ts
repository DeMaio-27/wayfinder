const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";
export type Coordinate = { lat: number; lon: number };
export type Place = Coordinate & { osm_type: string; osm_id: number; name: string; category: string; address: string | null; distance_km: number; duration_seconds: number; opening_hours: string | null };
export type RouteLeg = { distance_km: number; duration_seconds: number; geometry: { type: "LineString"; coordinates: [number, number][] } };
export type Directions = { outbound: RouteLeg; return_leg: RouteLeg | null; total_distance_km: number; total_duration_seconds: number; traffic_status: "provider_estimate" | "not_available" };
export type GeocodeResult = Coordinate & { label: string };
async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, { ...init, headers: { "Content-Type": "application/json", ...init?.headers } });
  if (!response.ok) { const body = await response.json().catch(() => null); throw new Error(typeof body?.detail === "string" ? body.detail : `Request failed (${response.status})`); }
  return response.json() as Promise<T>;
}
export const geocode = (query: string) => request<GeocodeResult[]>(`/api/geocode?q=${encodeURIComponent(query)}`);
export const getIsochrones = (payload: { origin: string | Coordinate; contours_minutes: number[]; departure?: string }) => request<any>("/api/isochrones", { method: "POST", body: JSON.stringify(payload) });
export const searchPlaces = (payload: { origin: string | Coordinate; categories: string[]; max_minutes: number; departure?: string; limit_per_category: number; round_trip: boolean }) => request<Place[]>("/api/places/search", { method: "POST", body: JSON.stringify(payload) });
export const getDirections = (payload: { origin: string | Coordinate; destination: string | Coordinate; departure?: string; round_trip: boolean; avoid_tolls: boolean }) => request<Directions>("/api/directions", { method: "POST", body: JSON.stringify(payload) });
