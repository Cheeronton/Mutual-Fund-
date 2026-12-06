"use client";

import Link from "next/link";
import { Button } from "@/components/ui/button";
import { addFundWithFeedback } from "@/components/funds/use-add-fund";
import type { Scheme } from "@/lib/api";
import { usePortfolio } from "@/lib/portfolio-store";

export function AddToPortfolio({ scheme, sample }: { scheme: Scheme; sample: boolean }) {
  const portfolio = usePortfolio();
  const added = portfolio.holdings.some((h) => h.slug === scheme.slug);
  return added ? (
    <p className="text-sm">
      In your portfolio.{" "}
      <Link href="/portfolio" className="text-link hover:underline">
        Go to portfolio
      </Link>
    </p>
  ) : (
    <Button
      onClick={() => addFundWithFeedback(scheme, { name: "", url: null, as_of: null, is_sample: sample })}
    >
      Add to portfolio
    </Button>
  );
}
