"use client";

import { Link2, Trash2, X } from "lucide-react";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import { FundMarker } from "@/components/funds/fund-chip";
import { FundSearch } from "@/components/funds/fund-search";
import { addFundWithFeedback } from "@/components/funds/use-add-fund";
import { SampleBadge } from "@/components/layout/page-header";
import { Button } from "@/components/ui/button";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import { ApiError, getNav, type NavResponse } from "@/lib/api";
import { formatDate, formatINR, formatNumber, formatPct } from "@/lib/format";
import { fundColor, MAX_FUNDS } from "@/lib/palette";
import {
  EMPTY,
  encodeShare,
  type Holding,
  parseNumberInput,
  removeFund,
  summarise,
  updateHolding,
} from "@/lib/portfolio";
import { setPortfolio, usePortfolio } from "@/lib/portfolio-store";
import { cn } from "@/lib/utils";
import { SharedLinkBanner } from "./shared-link-banner";

type NavState = Record<number, { data?: NavResponse; error?: string }>;

/** Loads the latest NAV for every plan entered in units. */
function useNavs(codes: number[]): NavState {
  const [navs, setNavs] = useState<NavState>({});
  const key = [...new Set(codes)].sort().join(",");
  useEffect(() => {
    const ctrl = new AbortController();
    for (const code of key ? key.split(",").map(Number) : []) {
      if (navs[code]?.data) continue;
      getNav(code, ctrl.signal)
        .then((data) => setNavs((n) => ({ ...n, [code]: { data } })))
        .catch((e: Error) => {
          if (e.name === "AbortError") return;
          setNavs((n) => ({
            ...n,
            [code]: { error: e instanceof ApiError ? e.message : "NAV not available." },
          }));
        });
    }
    return () => ctrl.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps -- refetch only when the set of codes changes
  }, [key]);
  return navs;
}

export function PortfolioBuilder() {
  const portfolio = usePortfolio();
  const { holdings, basis } = portfolio;
  const unitCodes = holdings.filter((h) => basis === "value" && h.mode === "units").map((h) => h.planCode);
  const navs = useNavs(unitCodes);
  const navValues = useMemo(
    () =>
      Object.fromEntries(
        Object.entries(navs)
          .filter(([, v]) => v.data)
          .map(([k, v]) => [Number(k), Number(v.data!.nav)]),
      ),
    [navs],
  );
  const summary = summarise(portfolio, navValues);
  const [confirmClear, setConfirmClear] = useState(false);
  const anySample = holdings.some((h) => h.sample);
  const enough = holdings.length >= 2;
  const hasErrors = summary.rows.some((r) => r.error) || summary.percentError !== null;

  const set = (slug: string, patch: Partial<Holding>) => setPortfolio((p) => updateHolding(p, slug, patch));

  async function copyShareLink() {
    const url = `${window.location.origin}/portfolio?p=${encodeShare(summary)}`;
    try {
      await navigator.clipboard.writeText(url);
      toast.success("Link copied. It contains fund codes and percentages only, no ₹ amounts.");
    } catch {
      toast.error("Couldn't copy automatically. Copy this link: " + url);
    }
  }

  return (
    <div className="space-y-6">
      <SharedLinkBanner />

      <div className="max-w-xl">
        <FundSearch label="Add a fund" onSelect={addFundWithFeedback} />
        <p className="mt-2 text-sm text-muted-foreground">
          {holdings.length} of {MAX_FUNDS} funds.
        </p>
      </div>

      {holdings.length === 0 ? (
        <div className="rounded-xl border bg-card px-5 py-8 text-sm text-muted-foreground">
          No funds added yet. Search above to add your first fund.
        </div>
      ) : (
        <section aria-labelledby="funds-title" className="rounded-xl border bg-card">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b px-4 py-3">
            <h2 id="funds-title" className="text-base">
              Your funds
            </h2>
            {basis === "percent" && (
              <Button
                variant="outline"
                size="sm"
                onClick={() =>
                  setPortfolio((p) => ({
                    ...p,
                    basis: "value",
                    holdings: p.holdings.map((h) => ({ ...h, percent: null })),
                  }))
                }
              >
                Enter ₹ amounts instead
              </Button>
            )}
          </div>

          {/* Column headings: shown on wide screens; each input also has its own label. */}
          <div
            aria-hidden
            className={cn(
              "hidden gap-4 border-b px-4 py-2 text-xs font-medium text-muted-foreground md:grid",
              basis === "value"
                ? "md:grid-cols-[minmax(0,2.4fr)_minmax(0,1.3fr)_auto_minmax(0,1.2fr)_minmax(0,1fr)_2rem]"
                : "md:grid-cols-[minmax(0,2.4fr)_minmax(0,1.3fr)_minmax(0,1fr)_2rem]",
            )}
          >
            <span>Fund</span>
            <span>Plan</span>
            {basis === "value" ? (
              <>
                <span>Enter as</span>
                <span>Amount or units</span>
                <span className="text-right">Value · share</span>
              </>
            ) : (
              <span>Allocation</span>
            )}
            <span />
          </div>

          <ol className="divide-y">
            {summary.rows.map((row, i) => {
              const h = row.holding;
              const { color, key } = fundColor(i);
              const nav = navs[h.planCode];
              const inputId = `value-${h.slug}`;
              const errId = `err-${h.slug}`;
              return (
                <li
                  key={h.slug}
                  data-testid="holding-row"
                  className={cn(
                    "grid grid-cols-1 gap-3 px-4 py-4 md:items-start md:gap-4",
                    basis === "value"
                      ? "md:grid-cols-[minmax(0,2.4fr)_minmax(0,1.3fr)_auto_minmax(0,1.2fr)_minmax(0,1fr)_2rem]"
                      : "md:grid-cols-[minmax(0,2.4fr)_minmax(0,1.3fr)_minmax(0,1fr)_2rem]",
                  )}
                >
                  <div className="flex min-w-0 items-start gap-2">
                    <span className="mt-1">
                      <FundMarker color={color} letter={key} />
                    </span>
                    <div className="min-w-0">
                      <Link href={`/funds/${h.slug}`} className="text-sm font-medium hover:underline">
                        {h.name}
                      </Link>
                      <p className="text-xs text-muted-foreground">
                        {h.amc}
                        {h.category ? ` · ${h.category}` : ""}
                      </p>
                      {h.sample && (
                        <p className="mt-1">
                          <SampleBadge />
                        </p>
                      )}
                    </div>
                  </div>

                  <div>
                    <label
                      htmlFor={`plan-${h.slug}`}
                      className="mb-1 block text-xs text-muted-foreground md:sr-only"
                    >
                      Plan
                    </label>
                    <select
                      id={`plan-${h.slug}`}
                      value={h.planCode}
                      onChange={(e) => set(h.slug, { planCode: Number(e.target.value) })}
                      className="h-9 w-full rounded-lg border border-input bg-card px-2 text-sm"
                    >
                      {h.plans.map((p) => (
                        <option key={p.code} value={p.code}>
                          {p.label}
                        </option>
                      ))}
                    </select>
                    <p className="mt-1 font-mono text-xs text-muted-foreground">Code {h.planCode}</p>
                  </div>

                  {basis === "value" ? (
                    <>
                      <div>
                        <span
                          className="mb-1 block text-xs text-muted-foreground md:sr-only"
                          id={`mode-${h.slug}`}
                        >
                          Enter as
                        </span>
                        <ToggleGroup
                          type="single"
                          variant="outline"
                          size="sm"
                          spacing={0}
                          value={h.mode}
                          aria-labelledby={`mode-${h.slug}`}
                          onValueChange={(v) => v && set(h.slug, { mode: v as Holding["mode"] })}
                        >
                          <ToggleGroupItem
                            value="amount"
                            className="px-2.5 data-[state=on]:bg-primary data-[state=on]:font-semibold data-[state=on]:text-primary-foreground"
                            aria-label={`Enter ${h.name} as a ₹ amount`}
                          >
                            ₹
                          </ToggleGroupItem>
                          <ToggleGroupItem
                            value="units"
                            className="px-2.5 data-[state=on]:bg-primary data-[state=on]:font-semibold data-[state=on]:text-primary-foreground"
                            aria-label={`Enter ${h.name} as units`}
                          >
                            Units
                          </ToggleGroupItem>
                        </ToggleGroup>
                      </div>

                      <div>
                        <label
                          htmlFor={inputId}
                          className="mb-1 block text-xs text-muted-foreground md:sr-only"
                        >
                          {h.mode === "amount" ? `Amount in ₹ for ${h.name}` : `Units of ${h.name}`}
                        </label>
                        <NumberInput
                          id={inputId}
                          ariaLabel={h.mode === "amount" ? `Amount in ₹ for ${h.name}` : `Units of ${h.name}`}
                          prefix={h.mode === "amount" ? "₹" : undefined}
                          value={h.mode === "amount" ? h.amount : h.units}
                          invalid={!!row.error}
                          describedBy={row.error ? errId : undefined}
                          onChange={(v) => set(h.slug, h.mode === "amount" ? { amount: v } : { units: v })}
                        />
                        {row.error && (
                          <p id={errId} className="mt-1 text-xs text-destructive">
                            {row.error}
                          </p>
                        )}
                        {h.mode === "units" && nav?.data && (
                          <p className="mt-1 text-xs text-muted-foreground">
                            NAV ₹{formatNumber(Number(nav.data.nav), 4)} as of {formatDate(nav.data.date)} ·{" "}
                            {nav.data.source.name}
                            {nav.data.may_be_stale && " (may be out of date)"}
                          </p>
                        )}
                        {h.mode === "units" && nav?.error && (
                          <p className="mt-1 text-xs text-destructive">{nav.error}</p>
                        )}
                      </div>

                      <div className="text-sm md:text-right" data-numeric>
                        <span className="text-xs text-muted-foreground md:sr-only">Value: </span>
                        <span className="num font-medium">
                          {row.value !== null ? formatINR(row.value) : "—"}
                        </span>
                        <span className="num block text-xs text-muted-foreground">
                          {row.share !== null ? `${formatPct(row.share, 1)} of portfolio` : ""}
                        </span>
                      </div>
                    </>
                  ) : (
                    <div>
                      <label
                        htmlFor={inputId}
                        className="mb-1 block text-xs text-muted-foreground md:sr-only"
                      >
                        Allocation % for {h.name}
                      </label>
                      <NumberInput
                        id={inputId}
                        ariaLabel={`Allocation % for ${h.name}`}
                        suffix="%"
                        value={h.percent}
                        invalid={!!row.error}
                        describedBy={row.error ? errId : undefined}
                        onChange={(v) => set(h.slug, { percent: v })}
                      />
                      {row.error && (
                        <p id={errId} className="mt-1 text-xs text-destructive">
                          {row.error}
                        </p>
                      )}
                    </div>
                  )}

                  <div className="flex justify-end">
                    <Button
                      variant="ghost"
                      size="icon-sm"
                      aria-label={`Remove ${h.name}`}
                      onClick={() => setPortfolio((p) => removeFund(p, h.slug))}
                    >
                      <X aria-hidden />
                    </Button>
                  </div>
                </li>
              );
            })}
          </ol>

          <div className="space-y-1 border-t px-4 py-3 text-sm">
            {basis === "value" && summary.total !== null && (
              <p className="flex justify-between font-medium">
                <span>Total</span>
                <span className="num">{formatINR(summary.total)}</span>
              </p>
            )}
            {basis === "percent" && summary.percentTotal !== null && (
              <p className="flex justify-between font-medium">
                <span>Total</span>
                <span className="num">{formatPct(summary.percentTotal, 1)}</span>
              </p>
            )}
            {summary.percentError && <p className="text-destructive">{summary.percentError}</p>}
            {summary.assumeEqual && (
              <p className="text-muted-foreground">
                No amounts yet. The analysis will assume equal ₹ in each fund.
              </p>
            )}
            {summary.incomplete && (
              <p className="text-muted-foreground">
                Some funds have no amount yet; they are left out of the shares above.
              </p>
            )}
            {anySample && (
              <p className="text-muted-foreground">
                Funds marked <SampleBadge /> are invented sample data for testing, not real schemes.
              </p>
            )}
          </div>
        </section>
      )}

      {holdings.length > 0 && (
        <div className="flex flex-wrap items-center gap-3">
          {enough && !hasErrors ? (
            <Button asChild size="lg" className="h-10 px-4">
              <Link href="/analysis">Check overlap</Link>
            </Button>
          ) : (
            <Button size="lg" className="h-10 px-4" disabled aria-describedby="check-help">
              Check overlap
            </Button>
          )}
          <Button
            variant="outline"
            size="lg"
            className="h-10 px-4"
            onClick={copyShareLink}
            disabled={hasErrors}
          >
            <Link2 aria-hidden /> Copy share link
          </Button>
          {confirmClear ? (
            <Button
              variant="destructive"
              size="lg"
              className="h-10 px-4"
              onClick={() => {
                setPortfolio(EMPTY);
                setConfirmClear(false);
              }}
            >
              <Trash2 aria-hidden /> Yes, remove all funds
            </Button>
          ) : (
            <Button variant="ghost" size="lg" className="h-10 px-4" onClick={() => setConfirmClear(true)}>
              Clear all
            </Button>
          )}
          {(!enough || hasErrors) && (
            <p id="check-help" className="text-sm text-muted-foreground">
              {!enough ? "Add at least two funds to compare." : "Fix the highlighted entries first."}
            </p>
          )}
        </div>
      )}
    </div>
  );
}

const grouped = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 4 });

function display(v: number | null): string {
  return v === null || Number.isNaN(v) ? "" : grouped.format(v);
}

/** Text input for numbers: accepts Indian grouping (1,00,000) and keeps the user's typing. */
function NumberInput({
  id,
  ariaLabel,
  value,
  onChange,
  invalid,
  describedBy,
  prefix,
  suffix,
}: {
  id: string;
  ariaLabel: string;
  value: number | null;
  onChange: (v: number | null) => void;
  invalid: boolean;
  describedBy?: string;
  prefix?: string;
  suffix?: string;
}) {
  const [text, setText] = useState(display(value));
  const [lastValue, setLastValue] = useState(value);
  if (value !== lastValue && !(Number.isNaN(value) && Number.isNaN(lastValue))) {
    // The stored value changed from outside (another tab, clear all): follow it,
    // unless it is just what the user's own typing produced.
    setLastValue(value);
    const parsed = parseNumberInput(text);
    if (value === null && parsed !== null && !Number.isNaN(parsed)) setText("");
    else if (value !== null && !Number.isNaN(value) && parsed !== value) setText(display(value));
  }
  return (
    <div className="relative">
      {prefix && (
        <span className="pointer-events-none absolute top-1/2 left-2.5 -translate-y-1/2 text-sm text-muted-foreground">
          {prefix}
        </span>
      )}
      <input
        id={id}
        aria-label={ariaLabel}
        inputMode="decimal"
        autoComplete="off"
        value={text}
        aria-invalid={invalid || undefined}
        aria-describedby={describedBy}
        onChange={(e) => {
          setText(e.target.value);
          onChange(parseNumberInput(e.target.value));
        }}
        className={cn(
          "num h-9 w-full rounded-lg border border-input bg-card text-right text-sm",
          prefix ? "pl-7" : "pl-2.5",
          suffix ? "pr-7" : "pr-2.5",
          invalid && "border-destructive",
        )}
      />
      {suffix && (
        <span className="pointer-events-none absolute top-1/2 right-2.5 -translate-y-1/2 text-sm text-muted-foreground">
          {suffix}
        </span>
      )}
    </div>
  );
}
