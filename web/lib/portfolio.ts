/**
 * Portfolio builder state: pure functions, no React and no storage.
 *
 * A portfolio has a basis:
 * - "value": each fund has a ₹ amount, or units × the latest NAV.
 * - "percent": each fund has a % allocation (used when opened from a share link,
 *   which never carries ₹ amounts).
 */

import { MAX_FUNDS } from "@/lib/palette";

export type PlanChoice = { code: number; label: string };

export type Holding = {
  slug: string;
  name: string;
  amc: string;
  category: string | null;
  planCode: number;
  plans: PlanChoice[];
  mode: "amount" | "units";
  amount: number | null; // ₹
  units: number | null;
  percent: number | null; // used when basis is "percent"
  sample: boolean;
};

export type Portfolio = { version: 1; basis: "value" | "percent"; holdings: Holding[] };

export const EMPTY: Portfolio = { version: 1, basis: "value", holdings: [] };

export const LIMITS = {
  maxAmount: 1e11, // ₹10,000 crore: anything above is a typo
  maxUnits: 1e10,
  percentTolerance: 0.5,
} as const;

export type FundToAdd = Pick<Holding, "slug" | "name" | "amc" | "category" | "plans" | "sample"> & {
  planCode: number;
};

export type AddResult = { portfolio: Portfolio; status: "added" | "duplicate" | "full" };

export function addFund(p: Portfolio, f: FundToAdd): AddResult {
  if (p.holdings.some((h) => h.slug === f.slug)) return { portfolio: p, status: "duplicate" };
  if (p.holdings.length >= MAX_FUNDS) return { portfolio: p, status: "full" };
  const h: Holding = { ...f, mode: "amount", amount: null, units: null, percent: null };
  return { portfolio: { ...p, holdings: [...p.holdings, h] }, status: "added" };
}

export function removeFund(p: Portfolio, slug: string): Portfolio {
  return { ...p, holdings: p.holdings.filter((h) => h.slug !== slug) };
}

export function updateHolding(p: Portfolio, slug: string, patch: Partial<Holding>): Portfolio {
  return { ...p, holdings: p.holdings.map((h) => (h.slug === slug ? { ...h, ...patch } : h)) };
}

/** Parses a user-typed number: allows Indian grouping commas and a leading ₹. */
export function parseNumberInput(raw: string): number | null {
  const s = raw.replace(/[₹,\s]/g, "");
  if (s === "") return null;
  if (!/^\d*\.?\d*$/.test(s) || s === ".") return Number.NaN;
  return Number(s);
}

export type RowError = string | null;

export function validateHolding(h: Holding, basis: Portfolio["basis"]): RowError {
  if (basis === "percent") {
    if (h.percent === null) return null;
    if (!Number.isFinite(h.percent) || h.percent <= 0) return "Enter a percentage above 0.";
    if (h.percent > 100) return "A fund can't be more than 100%.";
    return null;
  }
  if (h.mode === "amount") {
    if (h.amount === null) return null;
    if (!Number.isFinite(h.amount) || h.amount <= 0) return "Enter an amount above ₹0.";
    if (h.amount > LIMITS.maxAmount) return "That amount looks too large. Check for extra zeros.";
    return null;
  }
  if (h.units === null) return null;
  if (!Number.isFinite(h.units) || h.units <= 0) return "Enter units above 0.";
  if (h.units > LIMITS.maxUnits) return "That number of units looks too large.";
  return null;
}

export type Row = {
  holding: Holding;
  error: RowError;
  /** ₹ value, or null when unknown (no input yet, invalid input, or NAV still loading). */
  value: number | null;
  /** Share of the portfolio in %, or null when it can't be worked out. */
  share: number | null;
};

export type Summary = {
  rows: Row[];
  total: number | null;
  /** True when no fund has a usable value: the analysis will assume equal amounts. */
  assumeEqual: boolean;
  /** Some funds have values and some don't. */
  incomplete: boolean;
  percentTotal: number | null;
  percentError: string | null;
};

export function summarise(p: Portfolio, navs: Record<number, number | undefined>): Summary {
  if (p.basis === "percent") {
    const rows: Row[] = p.holdings.map((h) => {
      const error = validateHolding(h, "percent");
      return { holding: h, error, value: null, share: error ? null : h.percent };
    });
    const given = rows.filter((r) => r.share !== null);
    const percentTotal = given.length ? given.reduce((a, r) => a + (r.share ?? 0), 0) : null;
    const off = percentTotal !== null && Math.abs(percentTotal - 100) > LIMITS.percentTolerance;
    return {
      rows,
      total: null,
      assumeEqual: given.length === 0,
      incomplete: given.length > 0 && given.length < rows.length,
      percentTotal,
      percentError: off ? `Allocations add up to ${percentTotal!.toFixed(1)}%, not 100%.` : null,
    };
  }

  const rows: Row[] = p.holdings.map((h) => {
    const error = validateHolding(h, "value");
    let value: number | null = null;
    if (!error) {
      if (h.mode === "amount") value = h.amount;
      else if (h.units !== null) {
        const nav = navs[h.planCode];
        value = nav !== undefined ? h.units * nav : null;
      }
    }
    return { holding: h, error, value, share: null };
  });
  const valued = rows.filter((r) => r.value !== null && r.value > 0);
  const total = valued.length ? valued.reduce((a, r) => a + (r.value ?? 0), 0) : null;
  for (const r of rows) r.share = total && r.value !== null ? (r.value / total) * 100 : null;
  return {
    rows,
    total,
    assumeEqual: valued.length === 0,
    incomplete: valued.length > 0 && valued.length < rows.length,
    percentTotal: null,
    percentError: null,
  };
}

// ---------------------------------------------------------------- share links

/**
 * Share links carry only plan codes and % allocations: never ₹ amounts or anything
 * personal. Format: ?p=900001:40,900101:60 (percent optional: ?p=900001,900101).
 */
export function encodeShare(s: Summary): string {
  const parts = s.rows.map((r) => {
    const code = r.holding.planCode;
    return r.share === null ? `${code}` : `${code}:${Number(r.share.toFixed(1))}`;
  });
  return parts.join(",");
}

export type SharedEntry = { code: number; percent: number | null };

export function decodeShare(param: string | null): SharedEntry[] | null {
  if (!param) return null;
  const out: SharedEntry[] = [];
  const seen = new Set<number>();
  for (const part of param.split(",").slice(0, MAX_FUNDS)) {
    const m = /^(\d{6}):?(\d{1,3}(?:\.\d{1,2})?)?$/.exec(part.trim());
    if (!m) return null;
    const code = Number(m[1]);
    const percent = m[2] === undefined ? null : Number(m[2]);
    if (percent !== null && (percent <= 0 || percent > 100)) return null;
    if (seen.has(code)) continue;
    seen.add(code);
    out.push({ code, percent });
  }
  return out.length ? out : null;
}

// ------------------------------------------------------------------- storage

const KEY = "overlap.portfolio.v1";

function isHolding(x: unknown): x is Holding {
  if (typeof x !== "object" || x === null) return false;
  const h = x as Record<string, unknown>;
  const numOrNull = (v: unknown) => v === null || typeof v === "number";
  return (
    typeof h.slug === "string" &&
    typeof h.name === "string" &&
    typeof h.amc === "string" &&
    typeof h.planCode === "number" &&
    Array.isArray(h.plans) &&
    (h.mode === "amount" || h.mode === "units") &&
    numOrNull(h.amount) &&
    numOrNull(h.units) &&
    numOrNull(h.percent)
  );
}

export function parseStored(raw: string | null): Portfolio {
  if (!raw) return EMPTY;
  try {
    const p = JSON.parse(raw) as Partial<Portfolio>;
    if (p.version !== 1 || !Array.isArray(p.holdings)) return EMPTY;
    const holdings = p.holdings.filter(isHolding).slice(0, MAX_FUNDS);
    return { version: 1, basis: p.basis === "percent" ? "percent" : "value", holdings };
  } catch {
    return EMPTY;
  }
}

export function loadPortfolio(storage: Pick<Storage, "getItem"> | undefined): Portfolio {
  try {
    return parseStored(storage?.getItem(KEY) ?? null);
  } catch {
    return EMPTY; // storage blocked (private mode, disabled cookies)
  }
}

export function savePortfolio(storage: Pick<Storage, "setItem"> | undefined, p: Portfolio): boolean {
  try {
    storage?.setItem(KEY, JSON.stringify(p));
    return true;
  } catch {
    return false; // quota exceeded or storage blocked: keep working in memory
  }
}

export const STORAGE_KEY = KEY;
