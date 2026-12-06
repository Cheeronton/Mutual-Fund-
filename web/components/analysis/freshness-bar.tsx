import { AlertTriangle } from "lucide-react";
import { SampleBadge } from "@/components/layout/page-header";
import type { FundResult } from "@/lib/analysis";
import { formatDate } from "@/lib/format";
import { FundRef } from "./fund-ref";

/** As-of date and source for every fund's holdings, with a warning when dates differ. */
export function FreshnessBar({ funds, datesDiffer }: { funds: FundResult[]; datesDiffer: boolean }) {
  return (
    <section aria-labelledby="freshness-title" className="rounded-xl border bg-card p-4">
      <div className="flex flex-wrap items-center gap-2">
        <h2 id="freshness-title" className="text-sm font-semibold">
          Holdings data
        </h2>
        {datesDiffer && (
          <span className="inline-flex items-center gap-1 rounded-md border bg-muted px-2 py-0.5 text-xs font-medium">
            <AlertTriangle className="size-3.5" aria-hidden />
            Disclosure dates differ
          </span>
        )}
      </div>
      {datesDiffer && (
        <p className="mt-1 text-xs text-muted-foreground">
          Funds publish their monthly portfolios on different days, so some figures compare different months.
        </p>
      )}
      <ul className="mt-3 grid gap-2 text-sm sm:grid-cols-2">
        {funds.map((f, i) => (
          <li key={f.code} className="min-w-0">
            <FundRef fund={f} index={i} short />
            <p className="mt-0.5 flex flex-wrap items-center gap-x-1.5 pl-8 text-xs text-muted-foreground">
              {f.status === "ok" && f.as_of && f.source ? (
                <>
                  <span>Portfolio as of {formatDate(f.as_of)}</span>
                  <span aria-hidden>·</span>
                  {f.source.url ? (
                    <a href={f.source.url} className="text-link hover:underline" rel="noopener noreferrer">
                      {f.source.name}
                    </a>
                  ) : (
                    <span>{f.source.name}</span>
                  )}
                  {f.source.is_sample && <SampleBadge />}
                </>
              ) : (
                <span>No portfolio disclosure available yet. Left out of the analysis.</span>
              )}
            </p>
            {[...f.warnings, ...unresolved(f)].map((w) => (
              <p key={w} className="pl-8 text-xs text-muted-foreground">
                {w}
              </p>
            ))}
          </li>
        ))}
      </ul>
    </section>
  );
}

function unresolved(f: FundResult) {
  return f.unresolved_units.length
    ? [`Could not look through: ${f.unresolved_units.join(", ")}. Shown as fund units.`]
    : [];
}
