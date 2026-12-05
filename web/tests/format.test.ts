import { describe, expect, it } from "vitest";
import {
  fiscalYear,
  formatAUMCrore,
  formatAxisINR,
  formatDate,
  formatINR,
  formatINRCompact,
  formatMonth,
  formatPct,
  isMonthEnd,
  lakhToRupees,
  parseISODate,
} from "@/lib/format";

describe("formatINR", () => {
  it("uses Indian digit grouping", () => {
    expect(formatINR(12345678)).toBe("₹1,23,45,678");
    expect(formatINR(100000)).toBe("₹1,00,000");
    expect(formatINR(999)).toBe("₹999");
  });
  it("handles paise, negatives and bad input", () => {
    expect(formatINR(10500.5, { paise: true })).toBe("₹10,500.50");
    expect(formatINR(-50000)).toBe("-₹50,000");
    expect(formatINR(Number.NaN)).toBe("—");
  });
});

describe("formatINRCompact", () => {
  it("uses lakh and crore, never K/M/B", () => {
    expect(formatINRCompact(1240000)).toBe("₹12.4 L");
    expect(formatINRCompact(32000000)).toBe("₹3.2 Cr");
    expect(formatINRCompact(100000)).toBe("₹1 L");
    expect(formatINRCompact(45000)).toBe("₹45,000");
    expect(formatINRCompact(12345 * 1e7)).toBe("₹12,345 Cr");
    for (const v of [1e3, 1e6, 1e9, 1e12]) {
      expect(formatINRCompact(v)).not.toMatch(/[KMB]\b/);
    }
  });
  it("axis labels drop the rupee sign", () => {
    expect(formatAxisINR(5000000)).toBe("50 L");
  });
});

describe("percent and units", () => {
  it("formats percent", () => {
    expect(formatPct(6.6667)).toBe("6.67%");
    expect(formatPct(13.67, 1)).toBe("13.7%");
  });
  it("converts lakh and shows AUM in crore", () => {
    expect(lakhToRupees(2.5)).toBe(250000);
    expect(formatAUMCrore(54321.4)).toBe("₹54,321 Cr");
  });
});

describe("dates", () => {
  it("reads like 31 Oct 2026", () => {
    expect(formatDate("2026-10-31")).toBe("31 Oct 2026");
    expect(formatDate("2026-01-05")).toBe("5 Jan 2026");
    expect(formatMonth("2026-10-31")).toBe("Oct 2026");
  });
  it("rejects impossible dates", () => {
    expect(() => parseISODate("2026-02-30")).toThrow();
    expect(() => parseISODate("31/10/2026")).toThrow();
  });
  it("computes the April–March fiscal year", () => {
    expect(fiscalYear("2025-04-01")).toBe("FY26");
    expect(fiscalYear("2026-03-31")).toBe("FY26");
    expect(fiscalYear("2026-04-01")).toBe("FY27");
  });
  it("detects month-ends, including leap years", () => {
    expect(isMonthEnd("2026-10-31")).toBe(true);
    expect(isMonthEnd("2026-10-30")).toBe(false);
    expect(isMonthEnd("2028-02-29")).toBe(true);
    expect(isMonthEnd("2026-02-28")).toBe(true);
  });
});
