# Overlap: mutual fund portfolio overlap tracker (India)

An educational web app that shows Indian retail investors how much their mutual funds
overlap, which stocks they really own across all their funds, and how concentrated the
combined portfolio is. It describes; it never advises.

> **Status:** M2 (engine). The overlap engine, holdings tables and the analysis
> dashboard work end to end on SAMPLE portfolios. Real AMC holdings arrive in M3.

## Layout

| Folder      | What it is                                                         |
| ----------- | ------------------------------------------------------------------ |
| `web/`      | Next.js 16 (App Router), TypeScript, Tailwind CSS v4, shadcn/ui    |
| `api/`      | FastAPI: overlap engine, fund search, CAS parsing                  |
| `pipeline/` | Python data jobs: scheme master and NAV, monthly holdings ingest  |
| `fixtures/` | `sample/` synthetic test data; `amc/` one real file per AMC parser |
| `docs/`     | Architecture, methodology, ingest report, decision records         |

## Requirements

- Node.js 22 or later (developed on 24)
- Python 3.12
- GNU Make
- Git

## Setup

```sh
cp .env.example .env
make setup
```

On Windows, if the repo sits under a long path and `pip` fails with "No such file or
directory", put the virtual environment somewhere short. Create `local.mk` in the repo
root containing, for example:

```make
VENV = C:/Users/<you>/.venvs/overlap
```

## Everyday commands

| Command       | What it does                                                    |
| ------------- | --------------------------------------------------------------- |
| `make dev`    | API on http://localhost:8000 and web app on http://localhost:3000 |
| `make test`   | Formatting, lint, type checks and unit tests for all three parts |
| `make e2e`    | Production build of the web app, then Playwright browser tests  |
| `make db`      | Create or upgrade the local database (Alembic migrations)       |
| `make schemes` | Refresh the scheme master and latest NAVs from mfapi.in (slow)  |
| `make sample`  | Load the SAMPLE funds and portfolios into `api/data/sample.db`  |
| `make ingest`  | Monthly holdings ingest (from M3)                               |

The first `make schemes` looks up about 9,400 plans at 2 requests a second, so it takes
a few hours. Later runs re-check only new plans and a rolling slice of the rest. To try
the app without it, run `make sample` and start the API with
`DATABASE_URL=sqlite:///api/data/sample.db`.

Before the first `make e2e`, install the test browser once:
`npx --prefix web playwright install chromium`.

## Data and ground rules

- Real figures come only from mfapi.in (scheme list and NAVs) and AMC monthly portfolio
  disclosures (holdings, from M3). AMFI files are not used: see
  `docs/decisions/0002-m1-fund-data-source.md`.
  Development uses synthetic data in `fixtures/sample`, labelled **SAMPLE** in the UI.
- Every figure shows its as-of date and source.
- No accounts, no third-party trackers, no recommendations.

## Disclaimer

Educational tool only, not investment advice. Not a SEBI-registered investment adviser
or research analyst service. Data comes from AMC disclosures and may be delayed or
contain errors. Mutual fund investments are subject to market risks.
