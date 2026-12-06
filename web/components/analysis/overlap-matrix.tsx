"use client";

import { FundMarker } from "@/components/funds/fund-chip";
import { type AnalysisResponse, BAND_LABEL, findPair, heatStep } from "@/lib/analysis";
import { formatPct } from "@/lib/format";
import { fundColor } from "@/lib/palette";
import { cn } from "@/lib/utils";

const HEAT = {
  1: "bg-heat-1 text-heat-text-1",
  2: "bg-heat-2 text-heat-text-2",
  3: "bg-heat-3 text-heat-text-3",
  4: "bg-heat-4 text-heat-text-4",
  5: "bg-heat-5 text-heat-text-5",
} as const;

type Props = {
  data: AnalysisResponse;
  selected: [number, number] | null;
  onSelect: (a: number, b: number) => void;
};

/** Funds × funds heatmap of pairwise overlap O(A,B). Every cell is a button that opens the pair. */
export function OverlapMatrix({ data, selected, onSelect }: Props) {
  const funds = data.funds.map((f, index) => ({ f, index })).filter(({ f }) => f.status === "ok");
  const isSelected = (a: number, b: number) =>
    selected !== null &&
    ((selected[0] === a && selected[1] === b) || (selected[0] === b && selected[1] === a));

  return (
    <section aria-labelledby="matrix-title" className="rounded-xl border bg-card p-4">
      <h2 id="matrix-title" className="text-lg">
        Overlap between your funds
      </h2>
      <p className="mt-1 text-sm text-muted-foreground">
        Each cell is the weight two funds hold in common. Pick a cell to see the stocks behind it.
      </p>
      <div className="relative mt-4 overflow-x-auto">
        <table className="border-separate border-spacing-1 text-sm">
          <caption className="sr-only">
            Pairwise overlap, in % of portfolio weight. Rows and columns are your funds.
          </caption>
          <thead>
            <tr>
              <th scope="col" className="sticky left-0 z-10 bg-card">
                <span className="sr-only">Fund</span>
              </th>
              {funds.map(({ f, index }) => (
                <th key={f.code} scope="col" className="w-16 min-w-16 px-1 pb-1 font-normal">
                  <span className="flex justify-center" title={f.name}>
                    <FundMarker color={fundColor(index).color} letter={fundColor(index).key} />
                    <span className="sr-only">{f.name}</span>
                  </span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {funds.map(({ f: row, index: ri }) => (
              <tr key={row.code}>
                <th
                  scope="row"
                  className="sticky left-0 z-10 max-w-40 bg-card pr-2 text-left font-normal sm:max-w-64"
                >
                  <span className="flex items-center gap-1.5">
                    <FundMarker color={fundColor(ri).color} letter={fundColor(ri).key} />
                    <span className="truncate" title={row.name}>
                      {row.name}
                    </span>
                  </span>
                </th>
                {funds.map(({ f: col, index: ci }) => {
                  if (row.code === col.code) {
                    return (
                      <td
                        key={col.code}
                        className="h-10 rounded-md bg-muted text-center text-muted-foreground"
                      >
                        <span aria-hidden>—</span>
                        <span className="sr-only">Same fund</span>
                      </td>
                    );
                  }
                  const pair = findPair(data.pairs, row.code, col.code);
                  if (!pair) return <td key={col.code} />;
                  const step = heatStep(pair.overlap);
                  return (
                    <td key={col.code} className="p-0">
                      <button
                        type="button"
                        onClick={() => onSelect(row.code, col.code)}
                        aria-pressed={isSelected(row.code, col.code)}
                        aria-label={`Fund ${fundColor(ri).key} and Fund ${fundColor(ci).key}: ${formatPct(pair.overlap, 1)} overlap, ${BAND_LABEL[pair.band]}`}
                        className={cn(
                          "num transition-ui h-10 w-full rounded-md px-1 text-center font-medium hover:opacity-90",
                          HEAT[step],
                          isSelected(row.code, col.code) && "ring-2 ring-ring ring-offset-2 ring-offset-card",
                        )}
                      >
                        {pair.overlap.toFixed(1)}%
                      </button>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <HeatLegend low={data.bands.low_below} high={data.bands.high_above} note={data.bands.note} />
    </section>
  );
}

function HeatLegend({ low, high, note }: { low: number; high: number; note: string }) {
  const steps = [
    { step: 1, label: "under 10%" },
    { step: 2, label: "10–20%" },
    { step: 3, label: "20–40%" },
    { step: 4, label: "40–60%" },
    { step: 5, label: "60% and over" },
  ] as const;
  return (
    <div className="mt-4 space-y-2 text-xs text-muted-foreground">
      <ul className="flex flex-wrap gap-x-3 gap-y-1" aria-label="Colour scale">
        {steps.map((s) => (
          <li key={s.step} className="flex items-center gap-1">
            <span className={cn("size-3 rounded-sm", HEAT[s.step])} aria-hidden />
            {s.label}
          </li>
        ))}
      </ul>
      <p>
        Overlap below {low}% is often called low, {low}–{high}% moderate and above {high}% high. {note}
      </p>
    </div>
  );
}
