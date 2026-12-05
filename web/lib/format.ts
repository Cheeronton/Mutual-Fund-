/**
 * Indian number, currency and date formatting.
 * ₹ uses Indian digit grouping (₹1,23,45,678); compact form uses lakh (L) and
 * crore (Cr), never K/M/B. Dates read like "31 Oct 2026".
 */

const LAKH = 1e5;
const CRORE = 1e7;

const grouped0 = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 });
const grouped2 = new Intl.NumberFormat("en-IN", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

function sign(n: number) {
  return n < 0 ? "-" : "";
}

/** ₹1,23,45,678 (whole rupees by default). */
export function formatINR(value: number, opts: { paise?: boolean } = {}) {
  if (!Number.isFinite(value)) return "—";
  const abs = Math.abs(value);
  const body = opts.paise ? grouped2.format(abs) : grouped0.format(Math.round(abs));
  return `${sign(value)}₹${body}`;
}

/** Plain Indian grouping without the ₹ sign: 1,23,45,678. */
export function formatNumber(value: number, fractionDigits = 0) {
  if (!Number.isFinite(value)) return "—";
  return new Intl.NumberFormat("en-IN", {
    minimumFractionDigits: fractionDigits,
    maximumFractionDigits: fractionDigits,
  }).format(value);
}

function trimmed(n: number, digits: number) {
  // 12.0 → "12", 12.4 → "12.4"; keeps Indian grouping for large crore values.
  return new Intl.NumberFormat("en-IN", { maximumFractionDigits: digits }).format(n);
}

/** ₹12.4 L, ₹3.2 Cr, ₹1,234 Cr; below one lakh, full grouping (₹45,000). */
export function formatINRCompact(value: number, digits = 1) {
  if (!Number.isFinite(value)) return "—";
  const abs = Math.abs(value);
  if (abs >= CRORE) {
    const cr = abs / CRORE;
    return `${sign(value)}₹${trimmed(cr, cr >= 1000 ? 0 : digits)} Cr`;
  }
  if (abs >= LAKH) return `${sign(value)}₹${trimmed(abs / LAKH, digits)} L`;
  return formatINR(value);
}

/** Axis tick label without the ₹ sign: 50 L, 1.5 Cr, 45,000. */
export function formatAxisINR(value: number) {
  return formatINRCompact(value).replace("₹", "");
}

/** Percentage with fixed decimals: 6.67%. Takes a value already in percent. */
export function formatPct(value: number, digits = 2) {
  if (!Number.isFinite(value)) return "—";
  return `${value.toFixed(digits)}%`;
}

/** AMC files give market value in ₹ lakh; convert explicitly. */
export function lakhToRupees(lakh: number) {
  return lakh * LAKH;
}

export function croreToRupees(crore: number) {
  return crore * CRORE;
}

/** AUM is always shown in ₹ crore: "₹12,345 Cr". */
export function formatAUMCrore(crore: number) {
  if (!Number.isFinite(crore)) return "—";
  return `₹${grouped0.format(Math.round(crore))} Cr`;
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"] as const;

/** Parses "YYYY-MM-DD" as a calendar date (no timezone shift). */
export function parseISODate(iso: string) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso);
  if (!m) throw new Error(`Expected YYYY-MM-DD, got "${iso}"`);
  const [y, mo, d] = [Number(m[1]), Number(m[2]), Number(m[3])];
  const date = new Date(Date.UTC(y, mo - 1, d));
  if (date.getUTCMonth() !== mo - 1 || date.getUTCDate() !== d) {
    throw new Error(`Not a real date: "${iso}"`);
  }
  return date;
}

/** "31 Oct 2026" */
export function formatDate(iso: string) {
  const d = parseISODate(iso);
  return `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`;
}

/** "Oct 2026", for monthly disclosures. */
export function formatMonth(iso: string) {
  const d = parseISODate(iso);
  return `${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`;
}

/** Indian fiscal year (April–March): 2025-04-01 → "FY26", 2026-03-31 → "FY26". */
export function fiscalYear(iso: string) {
  const d = parseISODate(iso);
  const endYear = d.getUTCMonth() >= 3 ? d.getUTCFullYear() + 1 : d.getUTCFullYear();
  return `FY${String(endYear % 100).padStart(2, "0")}`;
}

/** True when the date is the last day of its month. */
export function isMonthEnd(iso: string) {
  const d = parseISODate(iso);
  const next = new Date(d);
  next.setUTCDate(d.getUTCDate() + 1);
  return next.getUTCDate() === 1;
}
