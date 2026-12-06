/** Typed client for the Overlap API. */

export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(/\/$/, "");

export type Source = { name: string; url: string | null; as_of: string | null; is_sample: boolean };

export type Plan = {
  code: number;
  plan: "direct" | "regular" | null;
  option: "growth" | "idcw" | null;
  label: string;
  is_active: boolean;
};

export type Scheme = {
  slug: string;
  name: string;
  amc: string;
  category: string | null;
  sub_category: string | null;
  asset_class: string;
  is_equity_oriented: boolean;
  default_plan: Plan | null;
  plans: Plan[];
};

export type SearchResponse = { query: string; results: Scheme[]; source: Source };

export type NavResponse = {
  code: number;
  nav: string; // decimal as string
  date: string; // YYYY-MM-DD
  source: Source;
  may_be_stale: boolean;
};

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  let r: Response;
  try {
    r = await fetch(`${API_URL}${path}`, {
      ...init,
      headers: { Accept: "application/json", ...(init.body ? { "Content-Type": "application/json" } : {}) },
    });
  } catch (e) {
    if ((e as Error).name === "AbortError") throw e;
    throw new ApiError("Can't reach the fund data service. Check your connection and try again.", 0);
  }
  if (!r.ok) {
    let detail = `Request failed (${r.status}).`;
    try {
      const body = (await r.json()) as { detail?: unknown };
      if (typeof body.detail === "string") detail = body.detail;
    } catch {
      /* keep the generic message */
    }
    throw new ApiError(detail, r.status);
  }
  return (await r.json()) as T;
}

function get<T>(path: string, signal?: AbortSignal) {
  return request<T>(path, { signal });
}

export function post<T>(path: string, body: unknown, signal?: AbortSignal) {
  return request<T>(path, { method: "POST", body: JSON.stringify(body), signal });
}

export function searchFunds(
  q: string,
  signal?: AbortSignal,
  scope: "equity_hybrid" | "all" = "equity_hybrid",
) {
  const params = new URLSearchParams({ q, scope, limit: "8" });
  return get<SearchResponse>(`/funds/search?${params}`, signal);
}

export function getFund(slug: string, signal?: AbortSignal) {
  return get<Scheme>(`/funds/${encodeURIComponent(slug)}`, signal);
}

export function getNav(code: number, signal?: AbortSignal) {
  return get<NavResponse>(`/plans/${code}/nav`, signal);
}
