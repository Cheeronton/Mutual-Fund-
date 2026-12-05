import { describe, expect, it } from "vitest";
import { comparePath, isValidIsin, isValidSlug, parseComparePair } from "@/lib/routes";

describe("route params", () => {
  it("validates slugs", () => {
    expect(isValidSlug("sample-fund-a")).toBe(true);
    expect(isValidSlug("Sample")).toBe(false);
    expect(isValidSlug("a--b")).toBe(false);
    expect(isValidSlug("../etc")).toBe(false);
  });
  it("validates ISINs", () => {
    expect(isValidIsin("INE000A01010")).toBe(true);
    expect(isValidIsin("ine000a01010")).toBe(false);
    expect(isValidIsin("US0378331005")).toBe(false);
  });
  it("parses compare pairs", () => {
    expect(parseComparePair("sample-fund-a-vs-sample-fund-b")).toEqual(["sample-fund-a", "sample-fund-b"]);
    expect(parseComparePair(comparePath("x", "y"))).toBeNull(); // full path, not a segment
    expect(parseComparePair("x-vs-y")).toEqual(["x", "y"]);
    expect(parseComparePair("x-vs-x")).toBeNull();
    expect(parseComparePair("x-vs-y-vs-z")).toBeNull();
    expect(parseComparePair("onlyone")).toBeNull();
  });
});
