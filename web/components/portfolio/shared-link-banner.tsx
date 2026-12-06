"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { searchFunds } from "@/lib/api";
import { decodeShare, type Holding, type Portfolio } from "@/lib/portfolio";
import { setPortfolio, usePortfolio } from "@/lib/portfolio-store";

/** Offers to open a portfolio from a share link (?p=code:pct,...). Never replaces silently. */
export function SharedLinkBanner() {
  const params = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();
  const current = usePortfolio();
  const [busy, setBusy] = useState(false);
  const raw = params.get("p");
  const shared = decodeShare(raw);

  if (raw === null) return null;
  const dismiss = () => router.replace(pathname, { scroll: false });
  if (!shared) {
    return (
      <div role="alert" className="rounded-xl border bg-card px-4 py-3 text-sm">
        This share link isn&apos;t valid.{" "}
        <button className="text-link underline" onClick={dismiss}>
          Dismiss
        </button>
      </div>
    );
  }

  async function open() {
    setBusy(true);
    const holdings: Holding[] = [];
    const missing: number[] = [];
    for (const entry of shared!) {
      try {
        const r = await searchFunds(String(entry.code), undefined, "all");
        const s = r.results[0];
        const plan = s?.plans.find((p) => p.code === entry.code);
        if (!s || !plan) {
          missing.push(entry.code);
          continue;
        }
        holdings.push({
          slug: s.slug,
          name: s.name,
          amc: s.amc,
          category: s.sub_category ?? s.category,
          plans: s.plans.map((p) => ({ code: p.code, label: p.label })),
          planCode: plan.code,
          mode: "amount",
          amount: null,
          units: null,
          percent: entry.percent,
          sample: r.source.is_sample,
        });
      } catch {
        missing.push(entry.code);
      }
    }
    const unique = holdings.filter((h, i) => holdings.findIndex((x) => x.slug === h.slug) === i);
    const hasPercents = unique.some((h) => h.percent !== null);
    const next: Portfolio = { version: 1, basis: hasPercents ? "percent" : "value", holdings: unique };
    setPortfolio(next);
    setBusy(false);
    if (missing.length)
      toast.error(`Couldn't find scheme code${missing.length > 1 ? "s" : ""} ${missing.join(", ")}.`);
    else toast.success("Shared portfolio opened.");
    dismiss();
  }

  return (
    <div
      role="region"
      aria-label="Shared portfolio"
      className="rounded-xl border bg-accent px-4 py-3 text-sm text-accent-foreground"
    >
      <p>
        This link shares {shared.length} fund{shared.length > 1 ? "s" : ""}
        {shared.some((s) => s.percent !== null) ? " with percentage allocations" : ""}. It has no ₹ amounts.
      </p>
      <div className="mt-2 flex flex-wrap gap-2">
        <Button size="sm" onClick={open} disabled={busy}>
          {current.holdings.length ? "Open it (replaces your list)" : "Open it"}
        </Button>
        <Button size="sm" variant="ghost" onClick={dismiss} disabled={busy}>
          Dismiss
        </Button>
      </div>
    </div>
  );
}
