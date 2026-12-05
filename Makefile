# Overlap: monorepo tasks. Works with GNU Make on Linux, macOS and Windows.
# Machine-specific overrides (e.g. VENV on Windows when the repo path is long) go in local.mk.
-include local.mk

ifeq ($(OS),Windows_NT)
  PYTHON ?= py -3.12
  VENV ?= .venv
  VPY := $(VENV)/Scripts/python.exe
else
  PYTHON ?= python3.12
  VENV ?= .venv
  VPY := $(VENV)/bin/python
endif

export NEXT_TELEMETRY_DISABLED := 1

.PHONY: help setup dev dev-api dev-web test test-web test-api test-pipeline lint format e2e ingest nav

help:
	@echo make setup   install everything: Python venv and web packages
	@echo make dev     run the API on port 8000 and the web app on port 3000
	@echo make test    lint, type-check and unit-test web, api and pipeline
	@echo make e2e     build the web app and run Playwright tests
	@echo make ingest  run the monthly holdings ingest
	@echo make nav     run the daily NAV refresh

setup:
	$(PYTHON) -m venv $(VENV)
	$(VPY) -m pip install --upgrade pip
	$(VPY) -m pip install -e "api[dev]" -e "pipeline[dev]"
	npm ci --prefix web

dev:
	$(MAKE) -j2 dev-api dev-web

dev-api:
	cd api && $(abspath $(VPY)) -m uvicorn app.main:app --reload --port 8000

dev-web:
	npm run dev --prefix web

test: test-web test-api test-pipeline

test-web:
	npm run format:check --prefix web
	npm run lint --prefix web
	npm run typecheck --prefix web
	npm run test --prefix web

test-api:
	cd api && $(abspath $(VPY)) -m ruff check . && $(abspath $(VPY)) -m black --check . && $(abspath $(VPY)) -m mypy app tests && $(abspath $(VPY)) -m pytest

test-pipeline:
	cd pipeline && $(abspath $(VPY)) -m ruff check . && $(abspath $(VPY)) -m black --check . && $(abspath $(VPY)) -m mypy overlap_pipeline tests && $(abspath $(VPY)) -m pytest

format:
	npm run format --prefix web
	$(VPY) -m black api pipeline
	$(VPY) -m ruff check --fix api pipeline

e2e:
	npm run build --prefix web
	npm run test:e2e --prefix web

ingest:
	cd pipeline && $(abspath $(VPY)) -m overlap_pipeline holdings

nav:
	cd pipeline && $(abspath $(VPY)) -m overlap_pipeline nav
