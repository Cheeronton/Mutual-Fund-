"use client";

import { useState } from "react";
import { BAND_LABEL, type FundResult, type Pair, type SecurityRef } from "@/lib/analysis";
import { formatNumber, formatPct } from "@/lib/format";
import { fundColor } from "@/lib/palette";
import { FundRef, type FundIndex } from "./fund-ref";

/** Detail for one pair: directional shares, common holdings and stocks unique to each fund. */
export function PairPanel({ pair, funds }: { pair: Pair; funds: FundIndex }) {
  const a = funds.get(pair.a);
  const b = funds.get(pair.b);
  if (!a || !b) return null;
  const la = fundColor(a.index).key;
  const lb = fundColor(b.index).key;

  return (
    <section aria-labelledby="pair-title" className="rounded-xl border bg-card p-4" id="pair">
      <h2 id="pair-title" className="text-lg">
        <span className="sr-only">Pair detail: </span>
        Fund {la} and Fund {lb}
      </h2>
      <div className="mt-2 flex flex-col gap-1 text-sm">
        <FundRef fund={a.fund} index={a.index} />
        <FundRef fund={b.fund} index={b.index} />
      </div>

      <dl className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
        <Stat
          label="Overlap"
          value={formatPct(pair.overlap, 1)}
          note={`${BAND_LABEL[pair.band]}, by rule of thumb`}
        />
        <Stat label={`Fund ${la} in shared stocks`} value={formatPct(pair.a_in_b, 1)} />
        <Stat label={`Fund ${lb} in shared stocks`} value={formatPct(pair.b_in_a, 1)} />
        <Stat
          label="Stocks in common"
          value={formatNumber(pair.common_count)}
          note={`Jaccard ${pair.jaccard.toFixed(2)}`}
        />
      </dl>
      <p className="mt-3 text-sm text-muted-foreground">
        {formatPct(pair.a_in_b, 1)} of Fund {la} is in stocks Fund {lb} also owns, and{" "}
        {formatPct(pair.b_in_a, 1)} of Fund {lb} is in stocks Fund {la} also owns.
      </p>

      <h3 className="mt-6 text-base">Stocks both funds hold</h3>
      {pair.common.length === 0 ? (
        <p className="mt-2 text-sm text-muted-foreground">These two funds hold no stocks in common.</p>
      ) : (
        <div className="relative mt-2 max-h-96 overflow-auto rounded-lg border">
          <table className="w-full text-sm">
            <caption className="sr-only">
              Stocks held by both Fund {la} and Fund {lb}, with each fund&apos;s weight and the smaller of the
              two, which counts towards overlap.
            </caption>
            <thead className="sticky top-0 bg-muted text-xs text-muted-foreground">
              <tr>
                <th scope="col" className="px-3 py-2 text-left font-medium">
                  Stock
                </th>
                <th scope="col" className="hidden px-3 py-2 text-left font-medium sm:table-cell">
                  Sector
                </th>
                <th scope="col" className="px-3 py-2 text-right font-medium">
                  In {la}
                </th>
                <th scope="col" className="px-3 py-2 text-right font-medium">
                  In {lb}
                </th>
                <th scope="col" className="px-3 py-2 text-right font-medium">
                  Counts
                </th>
              </tr>
            </thead>
            <tbody>
              {pair.common.map((c) => (
                <tr key={c.key} className="border-t hover:bg-muted/50">
                  <th scope="row" className="px-3 py-2 text-left font-normal">
                    {c.name}
                    <span className="block text-xs text-muted-foreground sm:hidden">{c.industry}</span>
                  </th>
                  <td className="hidden px-3 py-2 text-muted-foreground sm:table-cell">
                    {c.industry ?? "—"}
                  </td>
                  <td className="num px-3 py-2 text-right">{formatPct(c.weight_a)}</td>
                  <td className="num px-3 py-2 text-right">{formatPct(c.weight_b)}</td>
                  <td className="num px-3 py-2 text-right font-medium">{formatPct(c.contribution)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <div className="mt-6 grid gap-6 md:grid-cols-2">
        <UniqueList title={`Only in Fund ${la}`} fund={a.fund} items={pair.only_a} />
        <UniqueList title={`Only in Fund ${lb}`} fund={b.fund} items={pair.only_b} />
      </div>
    </section>
  );
}

function Stat({ label, value, note }: { label: string; value: string; note?: string }) {
  return (
    <div>
      <dt className="text-xs text-muted-foreground">{label}</dt>
      <dd className="num text-xl font-semibold">{value}</dd>
      {note && <dd className="text-xs text-muted-foreground">{note}</dd>}
    </div>
  );
}

const SHOW = 10;

function UniqueList({ title, fund, items }: { title: string; fund: FundResult; items: SecurityRef[] }) {
  const [all, setAll] = useState(false);
  const shown = all ? items : items.slice(0, SHOW);
  return (
    <div className="min-w-0">
      <h3 className="text-base">
        {title} <span className="num text-sm text-muted-foreground">({formatNumber(items.length)})</span>
      </h3>
      <p className="sr-only">Securities held by {fund.name} but not by the other fund.</p>
      {items.length === 0 ? (
        <p className="mt-2 text-sm text-muted-foreground">None.</p>
      ) : (
        <ul className="mt-2 divide-y rounded-lg border text-sm">
          {shown.map((s) => (
            <li key={s.key} className="flex justify-between gap-3 px-3 py-1.5">
              <span className="min-w-0 truncate">{s.name}</span>
              <span className="num shrink-0 text-muted-foreground">{formatPct(s.weight)}</span>
            </li>
          ))}
        </ul>
      )}
      {items.length > SHOW && (
        <button
          type="button"
          className="mt-2 text-sm text-link hover:underline"
          onClick={() => setAll((x) => !x)}
          aria-expanded={all}
        >
          {all ? "Show fewer" : `Show all ${formatNumber(items.length)}`}
        </button>
      )}
    </div>
  );
}
