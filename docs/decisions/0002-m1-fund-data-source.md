# 0002: Fund list and NAVs come from mfapi.in only

Date: 6 Dec 2026 · Status: accepted

## Context

M1 needs a scheme master (every open-ended plan, its AMC, category and ISINs) and the
latest NAV of each plan. The two public sources are AMFI's NAV files and mfapi.in, which
republishes the same data as JSON.

AMFI's website terms forbid public display, publishing, derivative works and storing a
significant portion of the data without written approval. This app would do all four.

## Decision

Use mfapi.in only. No AMFI file is downloaded, stored or shown. The owner made this call
on 5 Dec 2026.

## How the job behaves

- `python -m overlap_pipeline schemes` lists all schemes (`/mf`), keeps plans with an
  ISIN, and looks up each one (`/mf/{code}/latest`) for AMC, category and the latest NAV.
- Requests are throttled (default 2 a second), retried with back-off on 429 and 5xx,
  follow `Retry-After`, and send a descriptive User-Agent. The raw list is cached locally.
- If mfapi.in is unreachable, the job prints `STOPPED: …` and exits 1. It never fills
  gaps with made-up data.
- **Incomplete lists.** On 5 Dec 2026 mfapi.in briefly served a stale list of about
  23,000 schemes instead of about 38,000. The job now rejects any list under 1,000
  entries or more than 10% shorter than the last good run, and changes nothing.
- Plans are grouped into a parent scheme by AMC and normalised name. Mistakes go in
  `pipeline/mappings/plan_overrides.yaml`. Each run writes
  `docs/scheme_mapping_report.md` listing plans it could not map cleanly.
- A plan counts as active when its latest NAV is at most 30 days old and the scheme is
  open-ended.

## NAVs in the API

A cached NAV is fresh if it was fetched after the most recent 06:00 IST. Otherwise the
API fetches it once from mfapi.in; if that fails it serves the cached value marked
`may_be_stale`, with its date and source. SAMPLE NAVs never refresh.

## Consequences

- mfapi.in is a free community service with no SLA. If it disappears, NAV-based features
  stop until another permitted source is found.
- Categories follow SEBI's scheme categories as mfapi.in reports them.
