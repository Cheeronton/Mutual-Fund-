/** Overlap analysis: request building, API types and display helpers. */

import { post } from "@/lib/api";
import type { Portfolio, Summary } from "@/lib/portfolio";

export type AnalysisOptions = { equity_only: boolean; issuer_level: boolean; look_through: boolean };

export const DEFAULT_OPTIONS: AnalysisOptions = {
  equity_only: false,
  issuer_level: false,
  look_through: false,
};

export type AnalysisRequest = {
  holdings: { code: number; value: number | null }[];
  basis: Portfolio["basis"];
  options: AnalysisOptions;
};

export type HoldingsSource = { name: string; url: string | null; is_sample: boolean };

export type FundResult = {
  code: number;
  slug: string;
  name: string;
  amc: string;
  category: string | null;
  sub_category: string | null;
  is_arbitrage: boolean;
  status: "ok" | "no_holdings";
  as_of: string | null;
  source: HoldingsSource | null;
  aum_cr: number | null;
  value: number | null;
  share: number | null;
  disclosed_total: number | null;
  warnings: string[];
  unresolved_units: string[];
};

export type SecurityRef = { key: string; name: string; industry: string | null; weight: number };

export type CommonRow = {
  key: string;
  name: string;
  industry: string | null;
  weight_a: number;
  weight_b: number;
  contribution: number;
};

export type Pair = {
  a: number;
  b: number;
  overlap: number;
  a_in_b: number;
  b_in_a: number;
  common_count: number;
  jaccard: number;
  band: "low" | "moderate" | "high";
  common: CommonRow[];
  only_a: SecurityRef[];
  only_b: SecurityRef[];
};

export type Stock = {
  key: string;
  name: string;
  isin: string | null;
  instrument_type: string;
  industry: string | null;
  mcap_bucket: string | null;
  value: number | null;
  share: number;
  funds: number[];
};

export type Slice = { label: string; share: number };

export type AnalysisResponse = {
  basis: Portfolio["basis"];
  options: AnalysisOptions;
  assume_equal: boolean;
  total_value: number | null;
  funds: FundResult[];
  kpis: {
    highest_pair: { a: number; b: number; overlap: number } | null;
    shared_exposure: number;
    unique_stocks: number;
    effective_stocks: number | null;
    top10_share: number;
  };
  pairs: Pair[];
  stocks: Stock[];
  other: { label: string; share: number; value: number | null }[];
  sectors: Slice[];
  fund_sectors: Record<string, Slice[]>;
  mcap: Slice[];
  fund_mcap: Record<string, Slice[]>;
  dates_differ: boolean;
  has_sample: boolean;
  bands: { low_below: number; high_above: number; note: string };
};

/**
 * Turns the saved portfolio into an analysis request. Returns null when the
 * portfolio can't be analysed yet (too few funds, or a row has an error).
 */
export function buildRequest(
  p: Portfolio,
  summary: Summary,
  options: AnalysisOptions = DEFAULT_OPTIONS,
): AnalysisRequest | null {
  if (p.holdings.length < 2) return null;
  if (summary.rows.some((r) => r.error) || summary.percentError) return null;
  const holdings = summary.rows.map((r) => ({
    code: r.holding.planCode,
    value: p.basis === "percent" ? r.holding.percent : r.value,
  }));
  return { holdings, basis: p.basis, options };
}

export function runAnalysis(req: AnalysisRequest, signal?: AbortSignal) {
  return post<AnalysisResponse>("/analysis", req, signal);
}

/** Heat step 1–5 for an overlap %, on fixed cut-points so colours mean the same everywhere. */
export function heatStep(overlap: number): 1 | 2 | 3 | 4 | 5 {
  if (overlap < 10) return 1;
  if (overlap < 20) return 2;
  if (overlap < 40) return 3;
  if (overlap < 60) return 4;
  return 5;
}

export const BAND_LABEL: Record<Pair["band"], string> = {
  low: "Low",
  moderate: "Moderate",
  high: "High",
};

export function findPair(pairs: Pair[], x: number, y: number): Pair | undefined {
  return pairs.find((p) => (p.a === x && p.b === y) || (p.a === y && p.b === x));
}

/** The pair seen from `first`'s side, so "A" is always the fund the user picked first. */
export function orient(p: Pair, first: number): Pair {
  if (p.a === first) return p;
  return {
    ...p,
    a: p.b,
    b: p.a,
    a_in_b: p.b_in_a,
    b_in_a: p.a_in_b,
    common: p.common.map((c) => ({ ...c, weight_a: c.weight_b, weight_b: c.weight_a })),
    only_a: p.only_b,
    only_b: p.only_a,
  };
}
