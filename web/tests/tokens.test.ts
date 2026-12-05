import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { contrastRatio } from "@/lib/contrast";
import { fundColor, fundPalette, MAX_FUNDS } from "@/lib/palette";
import { heatScale, heatText, tokens } from "@/lib/tokens";

const AA_TEXT = 4.5;
const AA_UI = 3;

describe.each(["light", "dark"] as const)("%s theme contrast (WCAG 2.2 AA)", (theme) => {
  const t = tokens[theme];
  it.each([
    ["text on background", t.text, t.background],
    ["text on surface", t.text, t.surface],
    ["muted text on background", t.muted, t.background],
    ["muted text on surface", t.muted, t.surface],
    ["link on surface", t.link, t.surface],
    ["link on background", t.link, t.background],
    ["button text on accent", t.accentText, t.accent],
    ["up colour on surface", t.up, t.surface],
    ["down colour on surface", t.down, t.surface],
    ["SAMPLE label", t.sampleText, t.sample],
  ])("%s ≥ 4.5:1", (_label, fg, bg) => {
    expect(contrastRatio(fg, bg)).toBeGreaterThanOrEqual(AA_TEXT);
  });

  it("focus ring (accent) ≥ 3:1 against surface and background", () => {
    expect(contrastRatio(t.accent, t.surface)).toBeGreaterThanOrEqual(AA_UI);
    expect(contrastRatio(t.accent, t.background)).toBeGreaterThanOrEqual(AA_UI);
  });

  it("labels inside every heat cell are readable", () => {
    heatScale[theme].forEach((cell, i) => {
      expect(contrastRatio(heatText[theme][i], cell)).toBeGreaterThanOrEqual(AA_TEXT);
    });
  });
});

describe("heat scale", () => {
  it("light scale runs from #E6F4F1 to #134E4A", () => {
    expect(heatScale.light[0]).toBe("#E6F4F1");
    expect(heatScale.light[4]).toBe("#134E4A");
  });
  it("gets steadily more intense against the surface", () => {
    for (const theme of ["light", "dark"] as const) {
      const ratios = heatScale[theme].map((c) => contrastRatio(c, tokens[theme].surface));
      for (let i = 1; i < ratios.length; i++) expect(ratios[i]).toBeGreaterThan(ratios[i - 1]);
    }
  });
});

describe("fund palette", () => {
  it("has 10 unique colours with letters A–J", () => {
    expect(fundPalette).toHaveLength(10);
    expect(new Set(fundPalette.map((p) => p.color)).size).toBe(10);
    expect(fundPalette.map((p) => p.key).join("")).toBe("ABCDEFGHIJ");
  });
  it("leaves out the colours reserved for meaning", () => {
    const reserved = [tokens.light.up, tokens.light.down, tokens.light.accent];
    for (const p of fundPalette) expect(reserved).not.toContain(p.color);
  });
  it("rejects indexes outside the palette", () => {
    expect(fundColor(0).key).toBe("A");
    expect(() => fundColor(MAX_FUNDS)).toThrow(RangeError);
  });
});

describe("globals.css matches lib/tokens.ts", () => {
  const css = readFileSync(join(__dirname, "..", "app", "globals.css"), "utf8").toLowerCase();
  const block = (selector: string) => {
    const start = css.indexOf(`${selector} {`);
    return css.slice(start, css.indexOf("}", start));
  };
  const vars: Record<string, keyof typeof tokens.light> = {
    "--background": "background",
    "--card": "surface",
    "--border": "border",
    "--foreground": "text",
    "--muted-foreground": "muted",
    "--primary": "accent",
    "--link": "link",
    "--up": "up",
    "--down": "down",
  };
  it.each([
    [":root", "light"],
    [".dark", "dark"],
  ] as const)("%s", (selector, theme) => {
    const b = block(selector);
    for (const [cssVar, key] of Object.entries(vars)) {
      expect(b).toContain(`${cssVar}: ${tokens[theme][key].toLowerCase()};`);
    }
    heatScale[theme].forEach((c, i) => expect(b).toContain(`--heat-${i + 1}: ${c.toLowerCase()};`));
  });
});
