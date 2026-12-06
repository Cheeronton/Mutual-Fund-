"use client";

import { Info } from "lucide-react";
import { type ReactNode, useId, useState } from "react";
import type { AnalysisResponse } from "@/lib/analysis";
import { formatNumber, formatPct } from "@/lib/format";
import { fundColor } from "@/lib/palette";
import type { FundIndex } from "./fund-ref";

type Tile = { label: string; value: ReactNode; note?: ReactNode; formula: string };

/** Five headline numbers (§7.3). Each has a button that explains its formula in plain words. */
export function KpiStrip({ data, funds }: { data: AnalysisResponse; funds: FundIndex }) {
  const k = data.kpis;
  const hp = k.highest_pair;
  const letter = (code: number) => {
    const f = funds.get(code);
    return f ? fundColor(f.index).key : "?";
  };
  const tiles: Tile[] = [
    {
      label: "Highest pairwise overlap",
      value: hp ? formatPct(hp.overlap, 1) : "—",
      note: hp ? `Funds ${letter(hp.a)} and ${letter(hp.b)}` : "Needs two funds with holdings",
      formula:
        "For each pair of funds, add up the smaller of the two weights of every stock both hold. This is the largest of those totals.",
    },
    {
      label: "Shared-stock exposure",
      value: formatPct(k.shared_exposure, 1),
      note: "of your portfolio",
      formula: "The part of your whole portfolio that sits in stocks held by two or more of your funds.",
    },
    {
      label: "Unique stocks",
      value: formatNumber(k.unique_stocks),
      note: "across all funds",
      formula:
        "How many different securities your funds hold between them, not counting cash and derivatives.",
    },
    {
      label: "Effective number of stocks",
      value: k.effective_stocks === null ? "—" : formatNumber(k.effective_stocks, 1),
      note: "by weight",
      formula:
        "One divided by the sum of each stock's squared share of your portfolio. A portfolio of N equal stocks scores N; concentration pulls it down.",
    },
    {
      label: "Top-10 concentration",
      value: formatPct(k.top10_share, 1),
      note: "in your 10 largest stocks",
      formula: "The share of your whole portfolio held in your ten largest stock positions across all funds.",
    },
  ];
  return (
    <section aria-label="Key figures" className="grid grid-cols-2 gap-3 md:grid-cols-5">
      {tiles.map((t, i) => (
        <KpiTile key={t.label} tile={t} wide={i === 0} />
      ))}
    </section>
  );
}

function KpiTile({ tile, wide }: { tile: Tile; wide: boolean }) {
  const [open, setOpen] = useState(false);
  const id = useId();
  return (
    <div className={`rounded-xl border bg-card p-4 ${wide ? "col-span-2 md:col-span-1" : ""}`}>
      <div className="flex items-start justify-between gap-2">
        <p className="text-xs text-muted-foreground">{tile.label}</p>
        <button
          type="button"
          className="transition-ui -m-1 rounded-md p-1 text-muted-foreground hover:text-foreground"
          aria-expanded={open}
          aria-controls={id}
          aria-label={`How "${tile.label}" is worked out`}
          onClick={() => setOpen((o) => !o)}
        >
          <Info className="size-4" aria-hidden />
        </button>
      </div>
      <p className="num mt-1 text-2xl font-semibold">{tile.value}</p>
      {tile.note && <p className="mt-0.5 text-xs text-muted-foreground">{tile.note}</p>}
      <p id={id} hidden={!open} className="mt-2 border-t pt-2 text-xs text-muted-foreground">
        {tile.formula}
      </p>
    </div>
  );
}
