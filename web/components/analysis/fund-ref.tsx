import { FundMarker } from "@/components/funds/fund-chip";
import type { FundResult } from "@/lib/analysis";
import { fundColor } from "@/lib/palette";

/** Fund colour dot + letter + name. The letter keeps funds apart without relying on colour. */
export function FundRef({ fund, index, short }: { fund: FundResult; index: number; short?: boolean }) {
  const c = fundColor(index);
  return (
    <span className="inline-flex min-w-0 items-center gap-1.5">
      <FundMarker color={c.color} letter={c.key} />
      <span className={short ? "truncate" : undefined}>
        <span className="sr-only">Fund {c.key}: </span>
        {fund.name}
      </span>
    </span>
  );
}

export type FundIndex = Map<number, { fund: FundResult; index: number }>;

export function indexFunds(funds: FundResult[]): FundIndex {
  return new Map(funds.map((fund, index) => [fund.code, { fund, index }]));
}
