/** Parsing and validation for dynamic route params. */

const SLUG = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const ISIN = /^IN[A-Z0-9]{10}$/;

export function isValidSlug(s: string) {
  return s.length <= 160 && SLUG.test(s);
}

export function isValidIsin(s: string) {
  return ISIN.test(s);
}

/** "/compare/fund-a-vs-fund-b" → ["fund-a", "fund-b"]; null if malformed or the same fund twice. */
export function parseComparePair(pair: string): [string, string] | null {
  const parts = decodeURIComponent(pair).split("-vs-");
  if (parts.length !== 2) return null;
  const [a, b] = parts;
  if (!isValidSlug(a) || !isValidSlug(b) || a === b) return null;
  return [a, b];
}

export function comparePath(slugA: string, slugB: string) {
  return `/compare/${slugA}-vs-${slugB}`;
}
