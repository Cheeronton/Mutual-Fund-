/**
 * Fund series palette: 10 colours for up to 10 funds.
 *
 * Built from Paul Tol's colour-blind-safe "muted" and "bright" schemes and the
 * Okabe–Ito set, leaving out greens and pure reds (reserved for returns and
 * changes) and the brand teal. No 10-colour set stays fully distinct under every
 * kind of colour blindness, so colour is never the only cue: every fund also
 * carries a letter (A–J) wherever its colour appears.
 */
export const fundPalette = [
  { key: "A", color: "#332288", name: "indigo" },
  { key: "B", color: "#E69F00", name: "orange" },
  { key: "C", color: "#88CCEE", name: "sky" },
  { key: "D", color: "#882255", name: "wine" },
  { key: "E", color: "#DDCC77", name: "sand" },
  { key: "F", color: "#4477AA", name: "blue" },
  { key: "G", color: "#CC6677", name: "rose" },
  { key: "H", color: "#999933", name: "olive" },
  { key: "I", color: "#AA4499", name: "purple" },
  { key: "J", color: "#6B6B6B", name: "grey" },
] as const;

export const MAX_FUNDS = fundPalette.length;

export function fundColor(index: number) {
  if (!Number.isInteger(index) || index < 0 || index >= MAX_FUNDS) {
    throw new RangeError(`Fund index ${index} is outside 0–${MAX_FUNDS - 1}`);
  }
  return fundPalette[index];
}
