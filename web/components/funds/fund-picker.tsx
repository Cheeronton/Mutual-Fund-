"use client";

import Link from "next/link";
import { FundChip } from "@/components/funds/fund-chip";
import { FundSearch } from "@/components/funds/fund-search";
import { addFundWithFeedback } from "@/components/funds/use-add-fund";
import { Button } from "@/components/ui/button";
import { MAX_FUNDS } from "@/lib/palette";
import { removeFund } from "@/lib/portfolio";
import { setPortfolio, usePortfolio } from "@/lib/portfolio-store";

/** Home page: search, chosen funds as chips, and the next steps. */
export function FundPicker() {
  const portfolio = usePortfolio();
  const n = portfolio.holdings.length;
  return (
    <div className="max-w-2xl">
      <FundSearch label="Search for a fund" onSelect={addFundWithFeedback} />
      {n > 0 && (
        <ul aria-label="Chosen funds" className="mt-4 flex flex-wrap gap-2">
          {portfolio.holdings.map((h, i) => (
            <FundChip
              key={h.slug}
              index={i}
              name={h.name}
              onRemove={() => setPortfolio((p) => removeFund(p, h.slug))}
            />
          ))}
        </ul>
      )}
      <p className="mt-3 text-sm text-muted-foreground">
        {n === 0
          ? `Add 2 to ${MAX_FUNDS} funds.`
          : n === 1
            ? "Add at least one more fund to compare."
            : `${n} of ${MAX_FUNDS} funds chosen.`}
      </p>
      <div className="mt-6 flex flex-wrap gap-3">
        <Button asChild size="lg" className="h-10 px-4">
          <Link href="/portfolio">Check overlap</Link>
        </Button>
        <Button asChild size="lg" variant="outline" className="h-10 px-4">
          <Link href="/portfolio#cas">Upload CAS statement</Link>
        </Button>
        <Button asChild size="lg" variant="outline" className="h-10 px-4">
          <Link href="/portfolio#csv">Import CSV</Link>
        </Button>
      </div>
    </div>
  );
}
