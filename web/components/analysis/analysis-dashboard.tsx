"use client";

import Link from "next/link";
import { useEffect, useMemo, useState, useSyncExternalStore } from "react";
import { EmptyState, SampleBadge } from "@/components/layout/page-header";
import { Skeleton } from "@/components/ui/skeleton";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import {
  type AnalysisOptions,
  type AnalysisResponse,
  buildRequest,
  DEFAULT_OPTIONS,
  findPair,
  orient,
  runAnalysis,
} from "@/lib/analysis";
import { ApiError } from "@/lib/api";
import { formatINR } from "@/lib/format";
import { summarise } from "@/lib/portfolio";
import { usePortfolio } from "@/lib/portfolio-store";
import { navValuesOf, useNavs } from "@/lib/use-navs";
import { FreshnessBar } from "./freshness-bar";
import { indexFunds } from "./fund-ref";
import { HoldingsTable } from "./holdings-table";
import { KpiStrip } from "./kpi-strip";
import { OverlapMatrix } from "./overlap-matrix";
import { PairPanel } from "./pair-panel";

type Result = { key: string; data?: AnalysisResponse; error?: string };

const noop = () => () => {};

/** Results dashboard (§7.3), driven by the portfolio saved in this browser. */
export function AnalysisDashboard() {
  const hydrated = useSyncExternalStore(
    noop,
    () => true,
    () => false,
  );
  const portfolio = usePortfolio();
  const unitCodes = portfolio.holdings
    .filter((h) => portfolio.basis === "value" && h.mode === "units")
    .map((h) => h.planCode);
  const navs = useNavs(unitCodes);
  const navValues = useMemo(() => navValuesOf(navs), [navs]);
  const navsPending = unitCodes.some((c) => !navs[c]);
  const summary = summarise(portfolio, navValues);

  const [options, setOptions] = useState<AnalysisOptions>(DEFAULT_OPTIONS);
  const request = buildRequest(portfolio, summary, options);
  const key = request && !navsPending ? JSON.stringify(request) : null;

  const [result, setResult] = useState<Result | null>(null);
  const [selected, setSelected] = useState<[number, number] | null>(null);

  useEffect(() => {
    if (!key) return;
    const ctrl = new AbortController();
    runAnalysis(JSON.parse(key), ctrl.signal)
      .then((data) => setResult({ key, data }))
      .catch((e: Error) => {
        if (e.name === "AbortError") return;
        setResult({ key, error: e instanceof ApiError ? e.message : "The analysis could not be loaded." });
      });
    return () => ctrl.abort();
  }, [key]);

  if (!hydrated) return <DashboardSkeleton />;

  if (portfolio.holdings.length < 2) {
    return (
      <EmptyState>
        Add at least two funds on the{" "}
        <Link href="/portfolio" className="text-link hover:underline">
          Portfolio page
        </Link>{" "}
        to see how they overlap.
      </EmptyState>
    );
  }
  if (!request) {
    return (
      <EmptyState>
        Some amounts on the{" "}
        <Link href="/portfolio" className="text-link hover:underline">
          Portfolio page
        </Link>{" "}
        need fixing before the analysis can run.
      </EmptyState>
    );
  }

  const current = result && result.key === key ? result : null;
  const stale = result?.data && !current;
  if (current?.error) {
    return (
      <div role="alert" className="rounded-xl border bg-card px-5 py-6 text-sm">
        {current.error}
      </div>
    );
  }
  const data = current?.data ?? (stale ? result.data : undefined);
  if (!data) return <DashboardSkeleton />;

  const funds = indexFunds(data.funds);
  const pairKey = selected && findPair(data.pairs, selected[0], selected[1]) ? selected : null;
  const hp = data.kpis.highest_pair;
  const active = pairKey ?? (hp ? ([hp.a, hp.b] as [number, number]) : null);
  const activePair = active ? findPair(data.pairs, active[0], active[1]) : undefined;
  const analysed = data.funds.filter((f) => f.status === "ok").length;

  return (
    <div className="space-y-6" aria-busy={Boolean(stale)}>
      {data.has_sample && (
        <p className="flex flex-wrap items-center gap-2 rounded-xl border bg-card px-4 py-3 text-sm">
          <SampleBadge />
          These figures come from invented SAMPLE portfolios, for trying the tool. They are not real funds.
        </p>
      )}

      <Notes data={data} incomplete={summary.incomplete} />

      <OptionsBar options={options} onChange={setOptions} />

      <FreshnessBar funds={data.funds} datesDiffer={data.dates_differ} />

      {analysed < 2 ? (
        <EmptyState>
          At least two of your funds need a published portfolio to compare. The others are listed above.
        </EmptyState>
      ) : (
        <>
          <KpiStrip data={data} funds={funds} />
          <OverlapMatrix
            data={data}
            selected={active}
            onSelect={(a, b) => {
              setSelected([a, b]);
              document.getElementById("pair")?.scrollIntoView({ behavior: "smooth", block: "start" });
            }}
          />
          {activePair && active && <PairPanel pair={orient(activePair, active[0])} funds={funds} />}
          <HoldingsTable data={data} funds={funds} />
        </>
      )}
    </div>
  );
}

function Notes({ data, incomplete }: { data: AnalysisResponse; incomplete: boolean }) {
  const notes: string[] = [];
  if (data.basis === "percent") {
    notes.push("Using the allocations from a shared link, so no ₹ figures are shown.");
  } else if (data.assume_equal) {
    notes.push(
      incomplete
        ? "Some funds have no amount, so every fund is counted as an equal amount."
        : "No amounts entered, so every fund is counted as an equal amount.",
    );
  } else if (data.total_value !== null) {
    notes.push(`Based on ${formatINR(data.total_value)} across the funds with published portfolios.`);
  }
  if (data.funds.some((f) => f.is_arbitrage)) {
    notes.push(
      "Arbitrage funds hold matched stock and futures positions, so their stock weights overstate market exposure.",
    );
  }
  return (
    <ul className="space-y-1 text-sm text-muted-foreground">
      {notes.map((n) => (
        <li key={n}>{n}</li>
      ))}
    </ul>
  );
}

function OptionsBar({
  options,
  onChange,
}: {
  options: AnalysisOptions;
  onChange: (o: AnalysisOptions) => void;
}) {
  const groups = [
    {
      key: "equity_only",
      label: "Weights",
      items: [
        ["false", "Total portfolio"],
        ["true", "Equity only"],
      ],
    },
    {
      key: "issuer_level",
      label: "Match by",
      items: [
        ["false", "Security"],
        ["true", "Company"],
      ],
    },
    {
      key: "look_through",
      label: "Fund units",
      items: [
        ["false", "As held"],
        ["true", "Look through"],
      ],
    },
  ] as const;
  return (
    <div className="flex flex-wrap gap-x-6 gap-y-3" role="group" aria-label="Analysis options">
      {groups.map((g) => (
        <div key={g.key} className="flex items-center gap-2">
          <span id={`opt-${g.key}`} className="text-xs text-muted-foreground">
            {g.label}
          </span>
          <ToggleGroup
            type="single"
            variant="outline"
            size="sm"
            spacing={0}
            value={String(options[g.key])}
            aria-labelledby={`opt-${g.key}`}
            onValueChange={(v) => v && onChange({ ...options, [g.key]: v === "true" })}
          >
            {g.items.map(([value, text]) => (
              <ToggleGroupItem
                key={value}
                value={value}
                className="px-2.5 data-[state=on]:bg-primary data-[state=on]:font-semibold data-[state=on]:text-primary-foreground"
              >
                {text}
              </ToggleGroupItem>
            ))}
          </ToggleGroup>
        </div>
      ))}
    </div>
  );
}

function DashboardSkeleton() {
  return (
    <div className="space-y-6" aria-busy="true" aria-label="Loading the analysis">
      <Skeleton className="h-24 rounded-xl" />
      <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
        {Array.from({ length: 5 }, (_, i) => (
          <Skeleton key={i} className="h-24 rounded-xl" />
        ))}
      </div>
      <Skeleton className="h-64 rounded-xl" />
    </div>
  );
}
