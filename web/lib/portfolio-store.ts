"use client";

/**
 * Browser-side portfolio store: one shared copy, saved to localStorage, synced
 * across tabs. Components read it with usePortfolio().
 */

import { useSyncExternalStore } from "react";
import type { Scheme } from "@/lib/api";
import {
  addFund,
  EMPTY,
  loadPortfolio,
  type Portfolio,
  savePortfolio,
  STORAGE_KEY,
  type AddResult,
} from "@/lib/portfolio";

let state: Portfolio = EMPTY;
let loaded = false;
const listeners = new Set<() => void>();

function storage(): Storage | undefined {
  try {
    return typeof window === "undefined" ? undefined : window.localStorage;
  } catch {
    return undefined;
  }
}

function ensureLoaded() {
  if (!loaded && typeof window !== "undefined") {
    loaded = true;
    state = loadPortfolio(storage());
    window.addEventListener("storage", (e) => {
      if (e.key === STORAGE_KEY) {
        state = loadPortfolio(storage());
        listeners.forEach((l) => l());
      }
    });
  }
}

export function getPortfolio(): Portfolio {
  ensureLoaded();
  return state;
}

export function setPortfolio(next: Portfolio | ((p: Portfolio) => Portfolio)) {
  ensureLoaded();
  state = typeof next === "function" ? next(state) : next;
  savePortfolio(storage(), state);
  listeners.forEach((l) => l());
}

function subscribe(l: () => void) {
  listeners.add(l);
  return () => listeners.delete(l);
}

export function usePortfolio(): Portfolio {
  return useSyncExternalStore(subscribe, getPortfolio, () => EMPTY);
}

export function addScheme(s: Scheme, sample: boolean): AddResult["status"] {
  const plan = s.default_plan ?? s.plans[0];
  if (!plan) return "full";
  let status: AddResult["status"] = "added";
  setPortfolio((p) => {
    const r = addFund(p, {
      slug: s.slug,
      name: s.name,
      amc: s.amc,
      category: s.sub_category ?? s.category,
      plans: (s.plans.length ? s.plans : [plan]).map((x) => ({ code: x.code, label: x.label })),
      planCode: plan.code,
      sample,
    });
    status = r.status;
    return r.portfolio;
  });
  return status;
}
