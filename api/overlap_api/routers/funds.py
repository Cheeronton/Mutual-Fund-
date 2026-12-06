"""Fund search, scheme details and latest NAV."""

import re
from collections.abc import Iterator
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from overlap_api.db.models import SchemePlan
from overlap_api.funds.nav import Fetcher, NavUnavailable, latest_nav
from overlap_api.funds.search import PlanEntry, SchemeEntry
from overlap_api.funds.service import IndexCache, last_master_refresh

router = APIRouter(tags=["funds"])

SEARCH_SCOPES: dict[str, frozenset[str] | None] = {
    # Brief §13: open-ended equity and hybrid schemes (incl. equity index funds and ETFs).
    "equity_hybrid": frozenset({"equity", "hybrid", "index_equity", "etf_equity"}),
    "all": None,
}
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def get_db(request: Request) -> Iterator[Session]:
    with request.app.state.sessionmaker() as session:
        yield session


DB = Annotated[Session, Depends(get_db)]


def get_index_cache(request: Request) -> IndexCache:
    cache: IndexCache = request.app.state.index_cache
    return cache


def get_fetcher(request: Request) -> Fetcher:
    fetcher: Fetcher = request.app.state.nav_fetcher
    return fetcher


class PlanOut(BaseModel):
    code: int
    plan: Literal["direct", "regular"] | None
    option: Literal["growth", "idcw"] | None
    label: str
    is_active: bool


class SchemeOut(BaseModel):
    slug: str
    name: str
    amc: str
    category: str | None
    sub_category: str | None
    asset_class: str
    is_equity_oriented: bool
    default_plan: PlanOut | None
    plans: list[PlanOut]


class SourceOut(BaseModel):
    name: str
    url: str | None
    as_of: datetime | None
    is_sample: bool = False


def source_out(name: str, as_of: datetime | None) -> SourceOut:
    sample = name.upper().startswith("SAMPLE")
    return SourceOut(
        name="SAMPLE fixtures" if sample else "mfapi.in",
        url=None if sample else "https://www.mfapi.in/",
        as_of=as_of,
        is_sample=sample,
    )


class SearchOut(BaseModel):
    query: str
    results: list[SchemeOut]
    source: SourceOut


class NavOut(BaseModel):
    code: int
    nav: Decimal
    date: date
    source: SourceOut
    may_be_stale: bool


def plan_label(p: PlanEntry) -> str:
    plan = {"direct": "Direct", "regular": "Regular"}.get(p.plan or "", "Plan not stated")
    option = {"growth": "Growth", "idcw": "IDCW"}.get(p.option or "", "option not stated")
    return f"{plan} · {option}"


def _plan_out(p: PlanEntry) -> PlanOut:
    return PlanOut(
        code=p.code,
        plan=p.plan,
        option=p.option,
        label=plan_label(p),
        is_active=p.is_active,
    )


def scheme_out(e: SchemeEntry) -> SchemeOut:
    d = e.default_plan
    return SchemeOut(
        slug=e.slug,
        name=e.name,
        amc=e.amc,
        category=e.category,
        sub_category=e.sub_category,
        asset_class=e.asset_class,
        is_equity_oriented=e.is_equity_oriented,
        default_plan=_plan_out(d) if d else None,
        plans=[_plan_out(p) for p in e.plans if p.is_active],
    )


def _source(session: Session) -> SourceOut:
    last = last_master_refresh(session)
    return source_out(last[1] if last else "mfapi.in", last[0] if last else None)


@router.get("/funds/search", response_model=SearchOut)
def search_funds(
    db: DB,
    cache: Annotated[IndexCache, Depends(get_index_cache)],
    q: Annotated[str, Query(min_length=1, max_length=100)],
    scope: Literal["equity_hybrid", "all"] = "equity_hybrid",
    limit: Annotated[int, Query(ge=1, le=20)] = 10,
) -> SearchOut:
    results = cache.get(db).search(q, asset_classes=SEARCH_SCOPES[scope], limit=limit)
    return SearchOut(query=q, results=[scheme_out(e) for e in results], source=_source(db))


@router.get("/funds/{slug}", response_model=SchemeOut)
def get_fund(
    db: DB,
    cache: Annotated[IndexCache, Depends(get_index_cache)],
    slug: Annotated[str, Path(max_length=320)],
) -> SchemeOut:
    if not SLUG_RE.match(slug):
        raise HTTPException(404, "No such fund.")
    e = cache.get(db).by_slug(slug)
    if e is None:
        raise HTTPException(404, "No such fund.")
    return scheme_out(e)


@router.get("/plans/{code}/nav", response_model=NavOut)
def get_plan_nav(
    db: DB,
    fetch: Annotated[Fetcher, Depends(get_fetcher)],
    code: Annotated[int, Path(ge=100000, le=999999)],
) -> NavOut:
    plan = db.scalars(select(SchemePlan).where(SchemePlan.amfi_code == code)).first()
    if plan is None:
        raise HTTPException(404, "No such scheme code.")
    try:
        r = latest_nav(db, plan, fetch, datetime.now(UTC))
    except NavUnavailable as e:
        raise HTTPException(503, str(e)) from e
    return NavOut(
        code=code,
        nav=r.nav,
        date=r.date,
        source=source_out(r.source, r.fetched_at),
        may_be_stale=r.may_be_stale,
    )
