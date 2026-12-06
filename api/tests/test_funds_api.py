from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from overlap_api.db.models import Base, Nav, SchemePlan
from overlap_api.db.session import make_engine
from overlap_api.funds.nav import NavUnavailable, last_refresh_cutoff, latest_nav
from overlap_api.sources.mfapi import SchemeMeta


def test_search_returns_equity_and_hybrid_by_default(sample_client: TestClient) -> None:
    r = sample_client.get("/funds/search", params={"q": "sample"})
    assert r.status_code == 200
    body = r.json()
    names = [x["name"] for x in body["results"]]
    assert "Sample Flexi Cap Fund" in names
    assert "Sample Liquid Fund" not in names  # debt is outside the default scope
    assert body["source"]["is_sample"] is True
    flexi = next(x for x in body["results"] if x["name"] == "Sample Flexi Cap Fund")
    assert flexi["amc"] == "Sample Mutual Fund"
    assert flexi["default_plan"]["code"] == 900001
    assert flexi["default_plan"]["label"] == "Direct · Growth"


def test_search_scope_all(sample_client: TestClient) -> None:
    r = sample_client.get("/funds/search", params={"q": "liquid", "scope": "all"})
    assert [x["name"] for x in r.json()["results"]] == ["Sample Liquid Fund"]


def test_search_validates_input(sample_client: TestClient) -> None:
    assert sample_client.get("/funds/search", params={"q": ""}).status_code == 422
    assert sample_client.get("/funds/search", params={"q": "x" * 101}).status_code == 422
    assert sample_client.get("/funds/search", params={"q": "a", "limit": 50}).status_code == 422
    assert sample_client.get("/funds/search", params={"q": "a", "scope": "x"}).status_code == 422


def test_get_fund(sample_client: TestClient) -> None:
    r = sample_client.get("/funds/demo-mid-cap-fund")
    assert r.status_code == 200
    assert {p["code"] for p in r.json()["plans"]} == {900101, 900102}
    assert sample_client.get("/funds/nope").status_code == 404
    assert sample_client.get("/funds/Bad_Slug").status_code == 404


def test_sample_nav_is_served_without_calling_the_source(
    sample_client: TestClient, fetched: list[int]
) -> None:
    r = sample_client.get("/plans/900001/nav")
    assert r.status_code == 200
    body = r.json()
    assert Decimal(body["nav"]) == Decimal("101.25")
    assert body["date"] == "2026-12-04"
    assert body["source"]["is_sample"] is True
    assert fetched == []


def test_nav_unknown_code(sample_client: TestClient) -> None:
    assert sample_client.get("/plans/123456/nav").status_code == 404
    assert sample_client.get("/plans/12/nav").status_code == 422


# --- NAV freshness rules -------------------------------------------------------


def test_refresh_cutoff_is_6am_ist() -> None:
    # 05:00 IST on 5 Dec -> cutoff is 06:00 IST on 4 Dec (00:30 UTC)
    now = datetime(2026, 12, 4, 23, 30, tzinfo=UTC)
    assert last_refresh_cutoff(now) == datetime(2026, 12, 4, 0, 30, tzinfo=UTC)
    # 07:00 IST on 5 Dec -> cutoff is 06:00 IST on 5 Dec
    now = datetime(2026, 12, 5, 1, 30, tzinfo=UTC)
    assert last_refresh_cutoff(now) == datetime(2026, 12, 5, 0, 30, tzinfo=UTC)


@pytest.fixture
def db(tmp_path: Path) -> Session:
    engine = make_engine(f"sqlite:///{(tmp_path / 'nav.db').as_posix()}")
    Base.metadata.create_all(engine)
    s = Session(engine)
    s.add(SchemePlan(amfi_code=900500, name_raw="Sample Fund - Direct Plan - Growth"))
    s.commit()
    return s


def _meta(nav: str, d: date) -> SchemeMeta:
    return SchemeMeta(900500, "Sample", "Sample MF", None, None, None, None, d, Decimal(nav))


NOW = datetime(2026, 12, 5, 6, 0, tzinfo=UTC)


def _plan(db: Session) -> SchemePlan:
    return db.scalars(select(SchemePlan)).one()


def test_fresh_cache_does_not_refetch(db: Session) -> None:
    plan = _plan(db)
    db.add(
        Nav(
            scheme_plan_id=plan.id,
            date=date(2026, 12, 4),
            nav=Decimal("10"),
            source="mfapi.in",
            fetched_at=NOW,
        )
    )
    db.commit()
    calls: list[int] = []
    r = latest_nav(db, plan, lambda c: calls.append(c) or None, NOW + timedelta(hours=1))  # type: ignore[func-returns-value]
    assert r.nav == Decimal("10") and not r.may_be_stale and calls == []


def test_stale_cache_refetches_and_stores(db: Session) -> None:
    plan = _plan(db)
    db.add(
        Nav(
            scheme_plan_id=plan.id,
            date=date(2026, 12, 3),
            nav=Decimal("10"),
            source="mfapi.in",
            fetched_at=NOW - timedelta(days=2),
        )
    )
    db.commit()
    r = latest_nav(db, plan, lambda c: _meta("11.5", date(2026, 12, 4)), NOW)
    assert (r.nav, r.date, r.may_be_stale) == (Decimal("11.5"), date(2026, 12, 4), False)
    assert db.get(Nav, (plan.id, date(2026, 12, 4))) is not None


def test_source_down_serves_cache_and_says_so(db: Session) -> None:
    plan = _plan(db)
    db.add(
        Nav(
            scheme_plan_id=plan.id,
            date=date(2026, 12, 3),
            nav=Decimal("10"),
            source="mfapi.in",
            fetched_at=NOW - timedelta(days=2),
        )
    )
    db.commit()
    r = latest_nav(db, plan, lambda c: None, NOW)
    assert r.nav == Decimal("10") and r.may_be_stale


def test_no_cache_and_source_down_is_an_error(db: Session) -> None:
    with pytest.raises(NavUnavailable):
        latest_nav(db, _plan(db), lambda c: None, NOW)
