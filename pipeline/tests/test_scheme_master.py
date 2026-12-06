from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from overlap_api.db.models import AssetClass, Base, DataRefresh, Nav, Scheme, SchemePlan
from overlap_api.db.session import make_engine
from sqlalchemy import select
from sqlalchemy.orm import Session

from overlap_pipeline.jobs import scheme_master
from overlap_pipeline.sources.mfapi import ListedScheme, SchemeMeta

TODAY = date(2026, 12, 5)


def listed(code: int, name: str) -> ListedScheme:
    return ListedScheme(code, name, f"INF000S{code:05d}"[:12], None)


def meta(
    code: int,
    name: str,
    category: str = "Equity Scheme - Flexi Cap Fund",
    nav_date: date = TODAY,
) -> SchemeMeta:
    return SchemeMeta(
        code=code,
        name=name,
        fund_house="Sample Mutual Fund",
        scheme_type="Open Ended Schemes",
        scheme_category=category,
        isin_growth=None,
        isin_idcw=None,
        nav_date=nav_date,
        nav=Decimal("10.5"),
    )


@dataclass
class FakeClient:
    schemes: list[ListedScheme]
    metas: dict[int, SchemeMeta]
    calls: list[int] = field(default_factory=list)

    def list_schemes(self) -> tuple[list[ListedScheme], str]:
        return self.schemes, "0" * 64

    def latest(self, code: int) -> SchemeMeta | None:
        self.calls.append(code)
        return self.metas.get(code)


def padded(rows: list[ListedScheme]) -> list[ListedScheme]:
    """The job refuses lists under 1,000 entries; pad with legacy rows that have no ISIN."""
    return rows + [ListedScheme(800000 + i, f"Legacy {i}", None, None) for i in range(1000)]


@pytest.fixture
def session(tmp_path: Path) -> Session:
    engine = make_engine(f"sqlite:///{(tmp_path / 't.db').as_posix()}")
    Base.metadata.create_all(engine)
    return Session(engine)


def base_client() -> FakeClient:
    names = {
        1: "Sample Flexi Cap Fund - Direct Plan - Growth",
        2: "Sample Flexi Cap Fund - Regular Plan - IDCW",
        3: "Sample Liquid Fund - Direct Plan - Growth",
        4: "Sample Closed Fund - Direct Plan - Growth",
    }
    metas = {c: meta(c, n) for c, n in names.items()}
    metas[3] = meta(3, names[3], "Debt Scheme - Liquid Fund")
    metas[4] = meta(4, names[4], nav_date=date(2024, 1, 31))
    return FakeClient(padded([listed(c, n) for c, n in names.items()]), metas)


def test_groups_plans_into_parent_schemes(session: Session, tmp_path: Path) -> None:
    client = base_client()
    report = tmp_path / "report.md"
    s = scheme_master.run(session, client, today=TODAY, report_path=report)  # type: ignore[arg-type]

    assert s.with_isin == 4 and s.meta_checked == 4
    flexi = session.scalars(select(Scheme).where(Scheme.slug == "sample-flexi-cap-fund")).one()
    assert {p.amfi_code for p in flexi.plans} == {1, 2}
    assert flexi.asset_class is AssetClass.EQUITY and flexi.is_equity_oriented
    assert flexi.category == "Equity Scheme" and flexi.sub_category == "Flexi Cap Fund"
    plan2 = session.scalars(select(SchemePlan).where(SchemePlan.amfi_code == 2)).one()
    assert (plan2.plan, plan2.option) == ("regular", "idcw")
    assert session.get(Nav, (plan2.id, TODAY)) is not None
    assert "Scheme mapping report" in report.read_text(encoding="utf-8")


def test_stale_nav_means_inactive(session: Session) -> None:
    scheme_master.run(session, base_client(), today=TODAY)  # type: ignore[arg-type]
    closed = session.scalars(select(Scheme).where(Scheme.slug == "sample-closed-fund")).one()
    assert closed.is_active is False


def test_rejects_a_list_that_shrank(session: Session) -> None:
    client = base_client()
    scheme_master.run(session, client, today=TODAY)  # type: ignore[arg-type]
    client.schemes = client.schemes[:-200]  # 20% smaller
    with pytest.raises(scheme_master.ListRejected):
        scheme_master.run(session, client, today=TODAY)  # type: ignore[arg-type]
    last = session.scalars(select(DataRefresh).order_by(DataRefresh.id.desc())).first()
    assert last is not None and last.status == "rejected"
    # Nothing was deactivated by the bad list.
    assert session.scalars(select(SchemePlan).where(SchemePlan.amfi_code == 1)).one().is_active


def test_rejects_a_tiny_list(session: Session) -> None:
    client = FakeClient([listed(1, "Sample Fund - Direct Plan - Growth")], {})
    with pytest.raises(scheme_master.ListRejected):
        scheme_master.run(session, client, today=TODAY)  # type: ignore[arg-type]


def test_second_run_only_rechecks_a_slice(session: Session) -> None:
    client = base_client()
    scheme_master.run(session, client, today=TODAY)  # type: ignore[arg-type]
    client.calls.clear()
    scheme_master.run(session, client, today=TODAY, rolling_fraction=0.3)  # type: ignore[arg-type]
    assert len(client.calls) == 1  # ceil(3 active * 0.3)


def test_meta_cap_leaves_the_rest_pending(session: Session) -> None:
    s = scheme_master.run(session, base_client(), today=TODAY, max_meta=2)  # type: ignore[arg-type]
    assert s.meta_checked == 2 and s.pending_meta == 2


def test_overrides_regroup_a_plan(session: Session) -> None:
    client = base_client()
    ov = scheme_master.Overrides(base_name={3: "Sample Flexi Cap Fund"})
    scheme_master.run(session, client, today=TODAY, overrides=ov)  # type: ignore[arg-type]
    plan3 = session.scalars(select(SchemePlan).where(SchemePlan.amfi_code == 3)).one()
    assert plan3.scheme is not None and plan3.scheme.slug == "sample-flexi-cap-fund"
    # Plans that disagree on category are flagged for review, whichever came first.
    issues = [p.mapping_issue or "" for p in plan3.scheme.plans]
    assert any("category differs" in i for i in issues)


def test_unknown_at_source_is_reported(session: Session) -> None:
    client = base_client()
    del client.metas[2]
    s = scheme_master.run(session, client, today=TODAY)  # type: ignore[arg-type]
    assert s.not_found == 1
