"use client";

import { useEffect, useState } from "react";
import { ApiError, getNav, type NavResponse } from "@/lib/api";

export type NavState = Record<number, { data?: NavResponse; error?: string }>;

/** Loads the latest NAV for every plan entered in units. */
export function useNavs(codes: number[]): NavState {
  const [navs, setNavs] = useState<NavState>({});
  const key = [...new Set(codes)].sort().join(",");
  useEffect(() => {
    const ctrl = new AbortController();
    for (const code of key ? key.split(",").map(Number) : []) {
      if (navs[code]?.data) continue;
      getNav(code, ctrl.signal)
        .then((data) => setNavs((n) => ({ ...n, [code]: { data } })))
        .catch((e: Error) => {
          if (e.name === "AbortError") return;
          setNavs((n) => ({
            ...n,
            [code]: { error: e instanceof ApiError ? e.message : "NAV not available." },
          }));
        });
    }
    return () => ctrl.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps -- refetch only when the set of codes changes
  }, [key]);
  return navs;
}

/** Plan code -> NAV, for the plans whose NAV has loaded. */
export function navValuesOf(navs: NavState): Record<number, number> {
  return Object.fromEntries(
    Object.entries(navs)
      .filter(([, v]) => v.data)
      .map(([k, v]) => [Number(k), Number(v.data!.nav)]),
  );
}
