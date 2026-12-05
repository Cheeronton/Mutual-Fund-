# Overlap: mutual fund portfolio overlap tracker (India)

An educational web app that shows Indian retail investors how much their mutual funds
overlap, which stocks they really own across all their funds, and how concentrated the
combined portfolio is. It describes; it never advises.

> **Status:** M0 (scaffold). Pages are empty shells; no fund data is loaded yet.

## Layout

| Folder      | What it is                                                         |
| ----------- | ------------------------------------------------------------------ |
| `web/`      | Next.js 16 (App Router), TypeScript, Tailwind CSS v4, shadcn/ui    |
| `api/`      | FastAPI: overlap engine, fund search, CAS parsing                  |
| `pipeline/` | Python data jobs: NAV refresh, monthly holdings ingest             |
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
| `make ingest` | Monthly holdings ingest (from M3)                               |
| `make nav`    | Daily NAV refresh (from M1)                                     |

Before the first `make e2e`, install the test browser once:
`npx --prefix web playwright install chromium`.

## Data and ground rules

- Real figures come only from mfapi.in, AMFI and AMC monthly portfolio disclosures.
  Development uses synthetic data in `fixtures/sample`, labelled **SAMPLE** in the UI.
- Every figure shows its as-of date and source.
- No accounts, no third-party trackers, no recommendations.

## Disclaimer

Educational tool only, not investment advice. Not a SEBI-registered investment adviser
or research analyst service. Data comes from AMC disclosures and may be delayed or
contain errors. Mutual fund investments are subject to market risks.
