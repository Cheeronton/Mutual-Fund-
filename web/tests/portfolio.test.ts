import { describe, expect, it } from "vitest";
import {
  addFund,
  decodeShare,
  EMPTY,
  encodeShare,
  type FundToAdd,
  loadPortfolio,
  parseNumberInput,
  parseStored,
  type Portfolio,
  removeFund,
  savePortfolio,
  summarise,
  updateHolding,
} from "@/lib/portfolio";

const fund = (n: number): FundToAdd => ({
  slug: `sample-fund-${n}`,
  name: `Sample Fund ${n}`,
  amc: "Sample Mutual Fund",
  category: "Equity Scheme",
  plans: [{ code: 900000 + n, label: "Direct · Growth" }],
  planCode: 900000 + n,
  sample: true,
});

function withFunds(...ns: number[]): Portfolio {
  return ns.reduce((p, n) => addFund(p, fund(n)).portfolio, EMPTY);
}

describe("adding and removing funds", () => {
  it("adds, rejects duplicates and stops at 10", () => {
    let p = withFunds(1);
    expect(addFund(p, fund(1)).status).toBe("duplicate");
    p = withFunds(1, 2, 3, 4, 5, 6, 7, 8, 9, 10);
    expect(p.holdings).toHaveLength(10);
    expect(addFund(p, fund(11)).status).toBe("full");
  });
  it("removes by slug", () => {
    expect(removeFund(withFunds(1, 2), "sample-fund-1").holdings.map((h) => h.slug)).toEqual([
      "sample-fund-2",
    ]);
  });
});

describe("number input", () => {
  it("accepts Indian grouping and ₹", () => {
    expect(parseNumberInput("₹1,00,000")).toBe(100000);
    expect(parseNumberInput(" 2,500.75 ")).toBe(2500.75);
    expect(parseNumberInput("")).toBeNull();
    expect(parseNumberInput("12abc")).toBeNaN();
    expect(parseNumberInput("-5")).toBeNaN();
  });
});

describe("summarise by value", () => {
  it("computes ₹ value and share, including units × NAV", () => {
    let p = withFunds(1, 2);
    p = updateHolding(p, "sample-fund-1", { amount: 100000 });
    p = updateHolding(p, "sample-fund-2", { mode: "units", units: 500 });
    const s = summarise(p, { 900002: 100 }); // 500 units × ₹100 = ₹50,000
    expect(s.total).toBe(150000);
    expect(s.rows[0].share).toBeCloseTo(66.667, 2);
    expect(s.rows[1].value).toBe(50000);
    expect(s.assumeEqual).toBe(false);
  });
  it("leaves units without a NAV unvalued", () => {
    const p = updateHolding(withFunds(1), "sample-fund-1", { mode: "units", units: 10 });
    expect(summarise(p, {}).rows[0].value).toBeNull();
  });
  it("assumes equal amounts when nothing is entered", () => {
    const s = summarise(withFunds(1, 2), {});
    expect(s.assumeEqual).toBe(true);
    expect(s.total).toBeNull();
  });
  it("flags partial input", () => {
    const p = updateHolding(withFunds(1, 2), "sample-fund-1", { amount: 5000 });
    expect(summarise(p, {}).incomplete).toBe(true);
  });
  it("validates each row", () => {
    let p = withFunds(1, 2, 3);
    p = updateHolding(p, "sample-fund-1", { amount: 0 });
    p = updateHolding(p, "sample-fund-2", { amount: 1e12 });
    p = updateHolding(p, "sample-fund-3", { mode: "units", units: Number.NaN });
    const errors = summarise(p, {}).rows.map((r) => r.error);
    expect(errors[0]).toMatch(/above ₹0/);
    expect(errors[1]).toMatch(/too large/);
    expect(errors[2]).toMatch(/above 0/);
  });
});

describe("summarise by percent", () => {
  it("checks that allocations add up to 100", () => {
    let p: Portfolio = { ...withFunds(1, 2), basis: "percent" };
    p = updateHolding(p, "sample-fund-1", { percent: 60 });
    p = updateHolding(p, "sample-fund-2", { percent: 30 });
    expect(summarise(p, {}).percentError).toMatch(/90\.0%/);
    p = updateHolding(p, "sample-fund-2", { percent: 40 });
    expect(summarise(p, {}).percentError).toBeNull();
  });
});

describe("share links", () => {
  it("encode only codes and percentages", () => {
    let p = withFunds(1, 2);
    p = updateHolding(p, "sample-fund-1", { amount: 123456 });
    p = updateHolding(p, "sample-fund-2", { amount: 61728 });
    const link = encodeShare(summarise(p, {}));
    expect(link).toBe("900001:66.7,900002:33.3");
    expect(link).not.toContain("123456");
  });
  it("encode bare codes when there are no values", () => {
    expect(encodeShare(summarise(withFunds(1, 2), {}))).toBe("900001,900002");
  });
  it("decode and validate", () => {
    expect(decodeShare("900001:66.7,900002:33.3")).toEqual([
      { code: 900001, percent: 66.7 },
      { code: 900002, percent: 33.3 },
    ]);
    expect(decodeShare("900001,900001")).toEqual([{ code: 900001, percent: null }]);
    expect(decodeShare("900001:0")).toBeNull();
    expect(decodeShare("900001:150")).toBeNull();
    expect(decodeShare("12:50")).toBeNull();
    expect(decodeShare("<script>")).toBeNull();
    expect(decodeShare(null)).toBeNull();
  });
  it("keep at most 10 funds", () => {
    const many = Array.from({ length: 15 }, (_, i) => `${900001 + i}`).join(",");
    expect(decodeShare(many)).toHaveLength(10);
  });
});

describe("storage", () => {
  it("round-trips through localStorage", () => {
    const store = new Map<string, string>();
    const storage = {
      getItem: (k: string) => store.get(k) ?? null,
      setItem: (k: string, v: string) => void store.set(k, v),
    };
    const p = updateHolding(withFunds(1), "sample-fund-1", { amount: 5000 });
    expect(savePortfolio(storage, p)).toBe(true);
    expect(loadPortfolio(storage)).toEqual(p);
  });
  it("survives blocked or broken storage", () => {
    const blocked = {
      getItem: () => {
        throw new Error("SecurityError");
      },
      setItem: () => {
        throw new Error("QuotaExceededError");
      },
    };
    expect(loadPortfolio(blocked)).toEqual(EMPTY);
    expect(savePortfolio(blocked, EMPTY)).toBe(false);
    expect(loadPortfolio(undefined)).toEqual(EMPTY);
  });
  it("ignores corrupt or foreign data", () => {
    expect(parseStored("not json")).toEqual(EMPTY);
    expect(parseStored('{"version":2,"holdings":[]}')).toEqual(EMPTY);
    expect(parseStored('{"version":1,"holdings":[{"slug":1}]}').holdings).toEqual([]);
  });
});
