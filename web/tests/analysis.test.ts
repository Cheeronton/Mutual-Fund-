import { describe, expect, it } from "vitest";
import { buildRequest, findPair, heatStep, orient, type Pair } from "@/lib/analysis";
import { addFund, EMPTY, type FundToAdd, type Portfolio, summarise, updateHolding } from "@/lib/portfolio";

const fund = (n: number): FundToAdd => ({
  slug: `sample-fund-${n}`,
  name: `Sample Fund ${n}`,
  amc: "Sample Mutual Fund",
  category: "Equity Scheme",
  plans: [{ code: 900000 + n, label: "Direct · Growth" }],
  planCode: 900000 + n,
  sample: true,
});
const withFunds = (...ns: number[]): Portfolio => ns.reduce((p, n) => addFund(p, fund(n)).portfolio, EMPTY);

describe("buildRequest", () => {
  it("needs two funds", () => {
    const p = withFunds(1);
    expect(buildRequest(p, summarise(p, {}))).toBeNull();
  });
  it("sends ₹ values, or nulls when not entered", () => {
    let p = withFunds(1, 2);
    expect(buildRequest(p, summarise(p, {}))?.holdings).toEqual([
      { code: 900001, value: null },
      { code: 900002, value: null },
    ]);
    p = updateHolding(p, "sample-fund-1", { amount: 100000 });
    p = updateHolding(p, "sample-fund-2", { mode: "units", units: 10 });
    const req = buildRequest(p, summarise(p, { 900002: 50 }));
    expect(req).toEqual({
      basis: "value",
      holdings: [
        { code: 900001, value: 100000 },
        { code: 900002, value: 500 },
      ],
      options: { equity_only: false, issuer_level: false, look_through: false },
    });
  });
  it("sends percentages on a percent basis", () => {
    let p: Portfolio = { ...withFunds(1, 2), basis: "percent" };
    p = updateHolding(p, "sample-fund-1", { percent: 70 });
    p = updateHolding(p, "sample-fund-2", { percent: 30 });
    expect(buildRequest(p, summarise(p, {}))?.holdings.map((h) => h.value)).toEqual([70, 30]);
  });
  it("refuses rows with errors", () => {
    const p = updateHolding(withFunds(1, 2), "sample-fund-1", { amount: 0 });
    expect(buildRequest(p, summarise(p, {}))).toBeNull();
  });
});

describe("display helpers", () => {
  it("maps overlap to heat steps", () => {
    expect([0, 9.9, 10, 19.9, 20, 39.9, 40, 59.9, 60, 100].map(heatStep)).toEqual([
      1, 1, 2, 2, 3, 3, 4, 4, 5, 5,
    ]);
  });
  it("finds and orients pairs", () => {
    const pair: Pair = {
      a: 1,
      b: 2,
      overlap: 11,
      a_in_b: 14,
      b_in_a: 13,
      common_count: 1,
      jaccard: 0.5,
      band: "low",
      common: [{ key: "X", name: "Company X", industry: null, weight_a: 8, weight_b: 5, contribution: 5 }],
      only_a: [{ key: "Z", name: "Company Z", industry: null, weight: 5 }],
      only_b: [],
    };
    expect(findPair([pair], 2, 1)).toBe(pair);
    expect(findPair([pair], 2, 3)).toBeUndefined();
    const flipped = orient(pair, 2);
    expect([flipped.a, flipped.a_in_b, flipped.b_in_a]).toEqual([2, 13, 14]);
    expect(flipped.common[0]).toMatchObject({ weight_a: 5, weight_b: 8 });
    expect(flipped.only_b).toEqual(pair.only_a);
    expect(orient(pair, 1)).toBe(pair);
  });
});
