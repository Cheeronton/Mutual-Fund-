/**
 * Colour tokens as data, so tests can check WCAG contrast.
 * app/globals.css holds the same values as CSS variables; keep them in step.
 */
export const tokens = {
  light: {
    background: "#F7F7F4",
    surface: "#FFFFFF",
    border: "#E5E5E0",
    text: "#121417",
    muted: "#5F6670",
    accent: "#0F766E",
    accentText: "#FFFFFF",
    link: "#0F766E",
    up: "#15803D",
    down: "#B42318",
    sample: "#FDF2D6",
    sampleText: "#6B4A00",
  },
  dark: {
    background: "#0E1113",
    surface: "#161A1D",
    border: "#2A3035",
    text: "#E8EAED",
    muted: "#9AA3AD",
    accent: "#2DD4BF",
    accentText: "#0E1113",
    link: "#5EEAD4",
    up: "#4ADE80",
    down: "#F97066",
    sample: "#3A2E0A",
    sampleText: "#F5D77A",
  },
} as const;

/** Overlap heat scale: 5 steps of teal, low → high. */
export const heatScale = {
  light: ["#E6F4F1", "#B3E0D8", "#6FC1B4", "#2A9488", "#134E4A"],
  dark: ["#12302D", "#134E4A", "#1A6A62", "#3FB5A6", "#99E6DA"],
} as const;

/** Text colour to use on each heat step so labels inside cells stay readable. */
export const heatText = {
  light: ["#121417", "#121417", "#121417", "#121417", "#FFFFFF"],
  dark: ["#E8EAED", "#E8EAED", "#E8EAED", "#0E1113", "#0E1113"],
} as const;

export type ThemeName = keyof typeof tokens;
