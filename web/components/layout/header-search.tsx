"use client";

import { useRouter } from "next/navigation";
import { FundSearch } from "@/components/funds/fund-search";

/** Global search in the top bar: opens the fund's page. */
export function HeaderSearch() {
  const router = useRouter();
  return (
    <FundSearch
      size="sm"
      label="Search funds"
      hideLabel
      placeholder="Search funds"
      onSelect={(s) => router.push(`/funds/${s.slug}`)}
    />
  );
}
