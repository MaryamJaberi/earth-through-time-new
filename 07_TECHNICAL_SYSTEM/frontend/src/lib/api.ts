/**
 * Typed REST API Client connecting Next.js / MapLibre Frontend (Phases 6-7)
 * to the FastAPI / Local MVP Backend (/api/v1).
 */

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export type AtlasRole =
  | "PUBLIC_READER"
  | "REGISTERED_RESEARCHER"
  | "CURATOR"
  | "METADATA_EDITOR"
  | "SCHOLARLY_REVIEWER"
  | "COMMUNITY_REPRESENTATIVE"
  | "GOVERNANCE_ADMIN";

export async function atlasFetch<T>(
  path: string,
  options: RequestInit = {},
  role: AtlasRole = "PUBLIC_READER"
): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      "X-Atlas-Role": role,
      ...(options.headers || {}),
    },
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `API Error ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const atlasApi = {
  health: () => atlasFetch<{ status: string; variants_loaded: number }>("/health"),
  coverage: () => atlasFetch<{ kpis: Record<string, number>; regional_matrix: unknown[] }>("/coverage"),
  searchVariants: (params: Record<string, string>, role: AtlasRole = "PUBLIC_READER") =>
    atlasFetch(`/variants?${new URLSearchParams(params).toString()}`, {}, role),
  semanticSearch: (q: string, role: AtlasRole = "PUBLIC_READER") =>
    atlasFetch(`/search/semantic?q=${encodeURIComponent(q)}`, {}, role),
  compare: (codes: string[], role: AtlasRole = "PUBLIC_READER") =>
    atlasFetch(`/compare?codes=${encodeURIComponent(codes.join(","))}`, {}, role),
  graph: (center?: string, includeCharacters = true, role: AtlasRole = "PUBLIC_READER") =>
    atlasFetch(
      `/graph?include_characters=${includeCharacters}${center ? `&center=${encodeURIComponent(center)}` : ""}`,
      {},
      role
    ),
  mapGeoJson: (role: AtlasRole = "PUBLIC_READER") => atlasFetch("/map/geojson", {}, role),
  timeline: (params: Record<string, string> = {}, role: AtlasRole = "PUBLIC_READER") =>
    atlasFetch(`/timeline?${new URLSearchParams(params).toString()}`, {}, role),
  religionsEncyclopedia: (role: AtlasRole = "PUBLIC_READER") => atlasFetch("/encyclopedia/religions", {}, role),
  charactersEncyclopedia: (category?: string, role: AtlasRole = "PUBLIC_READER") =>
    atlasFetch(`/encyclopedia/characters${category ? `?category=${encodeURIComponent(category)}` : ""}`, {}, role),
  motifsEncyclopedia: (role: AtlasRole = "PUBLIC_READER") => atlasFetch("/encyclopedia/motifs", {}, role),
  sourcesEncyclopedia: (tier?: string, role: AtlasRole = "PUBLIC_READER") =>
    atlasFetch(`/encyclopedia/sources${tier ? `?tier=${encodeURIComponent(tier)}` : ""}`, {}, role),
  workflowQueue: (role: AtlasRole = "CURATOR") => atlasFetch("/workflow/queue", {}, role),
};
