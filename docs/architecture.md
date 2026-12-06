# Architecture

```
            ┌──────────── GitHub Actions cron ────────────┐
            │  daily NAV refresh   monthly holdings ingest │
            └──────────────┬───────────────────────────────┘
                           ▼
mfapi.in ─────────►  /pipeline (Python) ──► PostgreSQL ◄── /api (FastAPI) ◄── /web (Next.js)
AMC disclosures ──►  adapters, validation,               overlap engine,      pages, charts,
                     mapping, raw-file store             search, CAS parse    localStorage
```

- **/web**: Next.js App Router, TypeScript, Tailwind CSS v4, shadcn/ui (Radix). Holds
  no data of its own; reads from the API. The user's fund list lives in their browser.
- **/api**: FastAPI. Owns the overlap engine (pure functions), fund search and CAS
  parsing. Rate-limited, CORS restricted to the web origin.
- **/pipeline**: Python jobs that fetch, parse, validate and load data. One adapter per
  AMC behind a common interface (`overlap_pipeline/adapters/base.py`).
- **Database**: PostgreSQL in CI and production; SQLite for local development.
  Schema and migrations arrive in M2.

See `docs/decisions/` for the reasoning behind specific choices.
