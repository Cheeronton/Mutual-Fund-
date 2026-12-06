"use client";

import { ArrowDown, ArrowUp } from "lucide-react";
import { useMemo, useState } from "react";
import { FundMarker } from "@/components/funds/fund-chip";
import type { AnalysisResponse, Stock } from "@/lib/analysis";
import { formatINR, formatNumber, formatPct } from "@/lib/format";
import { fundColor } from "@/lib/palette";
import type { FundIndex } from "./fund-ref";

type SortKey = "name" | "industry" | "share";
const PAGE = 25;

/** Every security you own across all funds, with your exposure in ₹ and % (§6.4). */
export function HoldingsTable({ data, funds }: { data: AnalysisResponse; funds: FundIndex }) {
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState<{ key: SortKey; desc: boolean }>({ key: "share", desc: true });
  const [page, setPage] = useState(0);
  const showValue = data.total_value !== null;

  const rows = useMemo(() => {
    const q = query.trim().toLowerCase();
    const filtered = q
      ? data.stocks.filter(
          (s) => s.name.toLowerCase().includes(q) || (s.industry ?? "").toLowerCase().includes(q),
        )
      : data.stocks;
    const dir = sort.desc ? -1 : 1;
    const by = (s: Stock) => (sort.key === "share" ? s.share : (s[sort.key] ?? "").toLowerCase());
    return [...filtered].sort((x, y) => {
      const a = by(x);
      const b = by(y);
      return (a < b ? -1 : a > b ? 1 : 0) * dir;
    });
  }, [data.stocks, query, sort]);

  const pages = Math.max(1, Math.ceil(rows.length / PAGE));
  const current = Math.min(page, pages - 1);
  const shown = rows.slice(current * PAGE, current * PAGE + PAGE);

  const header = (key: SortKey, label: string, align: "left" | "right" = "left") => {
    const active = sort.key === key;
    return (
      <th
        scope="col"
        aria-sort={active ? (sort.desc ? "descending" : "ascending") : "none"}
        className={`px-3 py-2 font-medium ${align === "right" ? "text-right" : "text-left"}`}
      >
        <button
          type="button"
          className="inline-flex items-center gap-1 hover:text-foreground"
          onClick={() => {
            setSort((s) => ({ key, desc: s.key === key ? !s.desc : key === "share" }));
            setPage(0);
          }}
        >
          {label}
          {active &&
            (sort.desc ? (
              <ArrowDown className="size-3" aria-hidden />
            ) : (
              <ArrowUp className="size-3" aria-hidden />
            ))}
        </button>
      </th>
    );
  };

  return (
    <section aria-labelledby="holdings-title" className="rounded-xl border bg-card p-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 id="holdings-title" className="text-lg">
            What you own across all funds
          </h2>
          <p className="mt-1 text-sm text-muted-foreground">
            {formatNumber(data.stocks.length)} securities, combined by your{" "}
            {data.assume_equal
              ? "equal (assumed) amounts"
              : data.basis === "percent"
                ? "allocations"
                : "amounts"}
            .
          </p>
        </div>
        <label className="w-full sm:w-64">
          <span className="sr-only">Filter by stock or sector</span>
          <input
            type="search"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setPage(0);
            }}
            placeholder="Filter by stock or sector"
            maxLength={60}
            className="transition-ui h-9 w-full rounded-lg border border-input bg-card px-3 text-sm placeholder:text-muted-foreground"
          />
        </label>
      </div>

      <div className="relative mt-3 max-h-[36rem] overflow-auto rounded-lg border">
        <table className="w-full text-sm">
          <caption className="sr-only">
            Combined holdings, sortable by stock, sector or share of portfolio. Dots show which funds hold
            each stock.
          </caption>
          <thead className="sticky top-0 z-10 bg-muted text-xs text-muted-foreground">
            <tr>
              {header("name", "Stock")}
              {header("industry", "Sector")}
              <th scope="col" className="hidden px-3 py-2 text-left font-medium md:table-cell">
                Size
              </th>
              {showValue && (
                <th scope="col" className="px-3 py-2 text-right font-medium">
                  Your ₹
                </th>
              )}
              {header("share", "% of portfolio", "right")}
              <th scope="col" className="px-3 py-2 text-left font-medium">
                Held by
              </th>
            </tr>
          </thead>
          <tbody>
            {shown.map((s) => (
              <tr key={s.key} className="border-t hover:bg-muted/50">
                <th scope="row" className="px-3 py-2 text-left font-normal">
                  {s.name}
                  {s.isin && <span className="block font-mono text-xs text-muted-foreground">{s.isin}</span>}
                </th>
                <td className="px-3 py-2 text-muted-foreground">{s.industry ?? "—"}</td>
                <td className="hidden px-3 py-2 text-muted-foreground md:table-cell">
                  {s.mcap_bucket ?? "—"}
                </td>
                {showValue && (
                  <td className="num px-3 py-2 text-right">{s.value === null ? "—" : formatINR(s.value)}</td>
                )}
                <td className="num px-3 py-2 text-right">{formatPct(s.share)}</td>
                <td className="px-3 py-2">
                  <span className="flex flex-wrap gap-1.5">
                    {s.funds.map((code) => {
                      const f = funds.get(code);
                      if (!f) return null;
                      const c = fundColor(f.index);
                      return <FundMarker key={code} color={c.color} letter={c.key} />;
                    })}
                    <span className="sr-only">
                      {s.funds
                        .map((code) => funds.get(code))
                        .filter((f) => f !== undefined)
                        .map((f) => `Fund ${fundColor(f.index).key}`)
                        .join(", ")}
                    </span>
                  </span>
                </td>
              </tr>
            ))}
            {shown.length === 0 && (
              <tr>
                <td colSpan={6} className="px-3 py-6 text-center text-muted-foreground">
                  Nothing matches &ldquo;{query}&rdquo;.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {pages > 1 && (
        <nav aria-label="Holdings pages" className="mt-3 flex items-center justify-between text-sm">
          <button
            type="button"
            className="rounded-md border px-3 py-1.5 disabled:opacity-50"
            onClick={() => setPage(current - 1)}
            disabled={current === 0}
          >
            Previous
          </button>
          <span className="num text-muted-foreground">
            Page {current + 1} of {pages}
          </span>
          <button
            type="button"
            className="rounded-md border px-3 py-1.5 disabled:opacity-50"
            onClick={() => setPage(current + 1)}
            disabled={current >= pages - 1}
          >
            Next
          </button>
        </nav>
      )}

      {data.other.length > 0 && (
        <div className="mt-4">
          <h3 className="text-sm font-semibold">Not matched across funds</h3>
          <ul className="mt-2 divide-y rounded-lg border text-sm">
            {data.other.map((o) => (
              <li key={o.label} className="flex justify-between gap-3 px-3 py-2">
                <span>{o.label}</span>
                <span className="num text-muted-foreground">
                  {o.value !== null && `${formatINR(o.value)} · `}
                  {formatPct(o.share)}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
