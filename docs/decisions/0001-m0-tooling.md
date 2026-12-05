# 0001: Tooling choices made in M0

Date: 5 Dec 2026

## npm, not pnpm
Only `/web` is JavaScript, so a workspace manager adds little. `npm ci` is used in CI.

## Python venv + pip with pyproject.toml
No extra tool to install. `/api` and `/pipeline` are separate packages and can share
one virtual environment in development.

**Windows path length.** pip fails when the venv sits under a very long path, because
Windows limits paths to 260 characters unless long paths are enabled. The Makefile
reads `VENV` from an optional, git-ignored `local.mk`, so such machines can keep the
venv at a short path (for example `C:/Users/<you>/.venvs/overlap`).

## Own rate limiter instead of slowapi
slowapi 0.1.10 does not see routes added with `include_router` in FastAPI 0.165, so it
silently skipped every request. `api/app/ratelimit.py` is a small fixed-window limiter
with tests. It keeps counts in memory, so it holds for one API process only; a shared
store is needed before running several processes.

## Compare page URL
Next.js cannot mix a fixed string and two parameters in one path segment, so
`/compare/[slugA]-vs-[slugB]` is one parameter, `/compare/[pair]`, parsed and
validated by `web/lib/routes.ts`.

## Fund colours
`web/lib/palette.ts` uses 10 colours drawn from the Paul Tol and Okabe–Ito
colour-blind-safe sets, leaving out greens, reds and the brand teal. No set of 10
stays distinct for every kind of colour blindness, so each fund also carries a letter
(A–J) wherever its colour appears.

## GNU Make
GNU Make is GPL-licensed. It is a build tool only; nothing GPL is shipped with the app.
Approved by the project owner on 5 Dec 2026.
