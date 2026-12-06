"use client";

import { toast } from "sonner";
import type { Scheme, Source } from "@/lib/api";
import { MAX_FUNDS } from "@/lib/palette";
import { addScheme } from "@/lib/portfolio-store";

/** Adds a scheme to the portfolio and tells the user what happened. */
export function addFundWithFeedback(s: Scheme, source: Source) {
  const status = addScheme(s, source.is_sample);
  if (status === "duplicate") toast.info(`${s.name} is already in your list.`);
  else if (status === "full")
    toast.error(`You can compare up to ${MAX_FUNDS} funds. Remove one to add another.`);
  return status;
}
