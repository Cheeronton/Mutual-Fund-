/** Site-wide copy and links. The wordmark is a placeholder until a name is chosen. */
export const site = {
  name: "Overlap",
  tagline: "See what your mutual funds really own.",
  description:
    "An educational tool that shows how much your Indian mutual funds overlap, which stocks you really own across them, and how concentrated the combined portfolio is.",
} as const;

export const primaryNav = [
  { href: "/portfolio", label: "Portfolio" },
  { href: "/analysis", label: "Analysis" },
  { href: "/methodology", label: "Methodology" },
  { href: "/coverage", label: "Coverage" },
] as const;

export const footerNav = [
  { href: "/methodology", label: "Methodology" },
  { href: "/coverage", label: "Coverage" },
  { href: "/privacy", label: "Privacy" },
  { href: "/disclaimer", label: "Disclaimer" },
] as const;

/** Shown in the footer of every page (brief §10). */
export const disclaimer =
  "Educational tool only, not investment advice. This service is not a SEBI-registered investment adviser or research analyst. Data comes from AMC portfolio disclosures and public NAV feeds and may be delayed or contain errors. Mutual fund investments are subject to market risks; read all scheme-related documents carefully.";

export const dataSources = [
  { label: "mfapi.in", href: "https://www.mfapi.in/", use: "Scheme list and NAV" },
  {
    label: "AMC monthly portfolio disclosures",
    href: "/coverage",
    use: "Fund holdings",
  },
] as const;
