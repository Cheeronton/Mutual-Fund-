"""POST /analysis: overlap analysis of up to 10 funds (brief §6, §7.3).

The request carries plan codes and, optionally, ₹ amounts or % allocations. Nothing in
it is stored or logged.
"""

from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from overlap_api.analysis.holdings import (
    PortfolioCache,
    fund_input,
    is_arbitrage,
    latest_snapshot,
    make_resolver,
)
from overlap_api.db.models import Scheme, SchemePlan
from overlap_api.engine import Bands, FundInput, Options, SecurityInfo, analyse, band_for
from overlap_api.routers.funds import DB

router = APIRouter(tags=["analysis"])

BANDS = Bands()
RULE_OF_THUMB = "Rule of thumb, not advice."


def get_portfolio_cache(request: Request) -> PortfolioCache:
    cache: PortfolioCache = request.app.state.portfolio_cache
    return cache


Cache = Annotated[PortfolioCache, Depends(get_portfolio_cache)]


# ------------------------------------------------------------------------ request


class HoldingIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: int = Field(ge=100000, le=999999)
    value: float | None = Field(default=None, ge=0, le=1e12)


class OptionsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    equity_only: bool = False
    issuer_level: bool = False
    look_through: bool = False


class AnalysisIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    holdings: list[HoldingIn] = Field(min_length=1, max_length=10)
    # "value": ₹ amounts; "percent": allocations from a share link (no ₹ shown).
    basis: Literal["value", "percent"] = "value"
    options: OptionsIn = OptionsIn()


# ----------------------------------------------------------------------- response


class HoldingsSource(BaseModel):
    name: str
    url: str | None
    is_sample: bool


class FundOut(BaseModel):
    code: int
    slug: str
    name: str
    amc: str
    category: str | None
    sub_category: str | None
    is_arbitrage: bool
    status: Literal["ok", "no_holdings"]
    as_of: date | None
    source: HoldingsSource | None
    aum_cr: float | None
    value: float | None  # ₹ used for this fund (None when not in ₹)
    share: float | None  # % of the analysed portfolio
    disclosed_total: float | None
    warnings: list[str]
    unresolved_units: list[str]


class SecurityRef(BaseModel):
    key: str
    name: str
    industry: str | None
    weight: float


class CommonOut(BaseModel):
    key: str
    name: str
    industry: str | None
    weight_a: float
    weight_b: float
    contribution: float


class PairOut(BaseModel):
    a: int
    b: int
    overlap: float
    a_in_b: float
    b_in_a: float
    common_count: int
    jaccard: float
    band: Literal["low", "moderate", "high"]
    common: list[CommonOut]
    only_a: list[SecurityRef]
    only_b: list[SecurityRef]


class StockOut(BaseModel):
    key: str
    name: str
    isin: str | None
    instrument_type: str
    industry: str | None
    mcap_bucket: str | None
    value: float | None
    share: float
    funds: list[int]


class Slice(BaseModel):
    label: str
    share: float


class OtherRow(BaseModel):
    label: str
    share: float
    value: float | None


class HighestPair(BaseModel):
    a: int
    b: int
    overlap: float


class Kpis(BaseModel):
    highest_pair: HighestPair | None
    shared_exposure: float
    unique_stocks: int
    effective_stocks: float | None
    top10_share: float


class BandsOut(BaseModel):
    low_below: float
    high_above: float
    note: str


class AnalysisOut(BaseModel):
    basis: Literal["value", "percent"]
    options: OptionsIn
    assume_equal: bool
    total_value: float | None
    funds: list[FundOut]
    kpis: Kpis
    pairs: list[PairOut]
    stocks: list[StockOut]
    other: list[OtherRow]
    sectors: list[Slice]
    fund_sectors: dict[int, list[Slice]]
    mcap: list[Slice]
    fund_mcap: dict[int, list[Slice]]
    dates_differ: bool
    has_sample: bool
    bands: BandsOut


def _r(x: float, digits: int = 4) -> float:
    return round(x, digits)


def _slices(d: dict[str, float]) -> list[Slice]:
    return [Slice(label=k, share=_r(v)) for k, v in d.items()]


def _sample(source_name: str) -> bool:
    return source_name.upper().startswith("SAMPLE")


@router.post("/analysis", response_model=AnalysisOut)
def run_analysis(body: AnalysisIn, db: DB, cache: Cache) -> AnalysisOut:
    codes = [h.code for h in body.holdings]
    if len(set(codes)) != len(codes):
        raise HTTPException(422, "Each fund may appear only once.")
    if body.basis == "percent" and any(
        h.value is not None and h.value > 100 for h in body.holdings
    ):
        raise HTTPException(422, "Allocations must be between 0 and 100%.")

    plans = {
        p.amfi_code: p
        for p in db.scalars(
            select(SchemePlan)
            .where(SchemePlan.amfi_code.in_(codes))
            .options(joinedload(SchemePlan.scheme).joinedload(Scheme.amc))
        )
    }
    missing = [c for c in codes if c not in plans or plans[c].scheme is None]
    if missing:
        raise HTTPException(404, f"Unknown fund code: {', '.join(map(str, missing))}.")
    scheme_ids = [plans[c].scheme_id for c in codes]
    if len(set(scheme_ids)) != len(scheme_ids):
        raise HTTPException(422, "Two plans of the same scheme share one portfolio; keep only one.")

    inputs: list[FundInput] = []
    amounts: list[float | None] = []
    fund_rows: list[dict[str, object]] = []
    scheme_to_code: dict[str, int] = {}
    for h in body.holdings:
        scheme = plans[h.code].scheme
        if scheme is None:  # checked above; keeps the type checker informed
            raise HTTPException(404, f"Unknown fund code: {h.code}.")
        snap = latest_snapshot(db, scheme.id)
        row: dict[str, object] = {
            "code": h.code,
            "slug": scheme.slug,
            "name": scheme.name,
            "amc": scheme.amc.name,
            "category": scheme.category,
            "sub_category": scheme.sub_category,
            "is_arbitrage": is_arbitrage(scheme),
            "status": "no_holdings",
            "as_of": None,
            "source": None,
            "aum_cr": None,
            "value": None,
            "share": None,
            "disclosed_total": None,
            "warnings": [],
            "unresolved_units": [],
        }
        if snap is not None:
            row.update(
                status="ok",
                as_of=snap.as_of_date,
                source=HoldingsSource(
                    name=snap.source_name, url=snap.source_url, is_sample=_sample(snap.source_name)
                ),
                aum_cr=float(snap.aum_cr) if snap.aum_cr is not None else None,
            )
            inputs.append(fund_input(scheme, snap, cache.get(db, snap.id)))
            amounts.append(h.value)
            scheme_to_code[str(scheme.id)] = h.code
        fund_rows.append(row)

    options = Options(**body.options.model_dump())
    result = analyse(inputs, amounts, options, make_resolver(db, cache))
    in_rupees = body.basis == "value" and not result.assume_equal

    def money(x: float) -> float | None:
        return _r(x, 2) if in_rupees else None

    def pct_of_total(x: float) -> float:
        return x * 100 / result.total if result.total else 0.0

    views = {v.id: v for v in result.funds}
    for v, value in zip(result.funds, result.values, strict=True):
        row = next(r for r in fund_rows if r["code"] == scheme_to_code[v.id])
        row.update(
            value=money(value),
            share=_r(pct_of_total(value)),
            disclosed_total=_r(v.disclosed_total),
            warnings=v.warnings,
            unresolved_units=v.unresolved_units,
        )

    def info(key: str) -> SecurityInfo:
        return result.info[key]

    def ref(key: str, weight: float) -> SecurityRef:
        i = info(key)
        return SecurityRef(key=key, name=i.name, industry=i.industry, weight=_r(weight))

    pairs = [
        PairOut(
            a=scheme_to_code[p.a],
            b=scheme_to_code[p.b],
            overlap=_r(p.overlap),
            a_in_b=_r(p.a_in_b),
            b_in_a=_r(p.b_in_a),
            common_count=p.common_count,
            jaccard=_r(p.jaccard),
            band=band_for(p.overlap, BANDS).value,
            common=[
                CommonOut(
                    key=c.key,
                    name=info(c.key).name,
                    industry=info(c.key).industry,
                    weight_a=_r(c.weight_a),
                    weight_b=_r(c.weight_b),
                    contribution=_r(c.contribution),
                )
                for c in p.common
            ],
            only_a=[ref(k, views[p.a].weights[k]) for k in p.only_a],
            only_b=[ref(k, views[p.b].weights[k]) for k in p.only_b],
        )
        for p in result.pairs
    ]

    hp = result.highest_pair
    as_of = {r["as_of"] for r in fund_rows if r["as_of"] is not None}
    return AnalysisOut(
        basis=body.basis,
        options=body.options,
        assume_equal=result.assume_equal,
        total_value=money(result.total) if inputs else None,
        funds=[FundOut.model_validate(r) for r in fund_rows],
        kpis=Kpis(
            highest_pair=(
                HighestPair(a=scheme_to_code[hp.a], b=scheme_to_code[hp.b], overlap=_r(hp.overlap))
                if hp
                else None
            ),
            shared_exposure=_r(result.shared_exposure),
            unique_stocks=result.unique_stocks,
            effective_stocks=_r(result.effective_stocks, 2) if result.effective_stocks else None,
            top10_share=_r(result.top10_share),
        ),
        pairs=pairs,
        stocks=[
            StockOut(
                key=s.key,
                name=info(s.key).name,
                isin=info(s.key).isin,
                instrument_type=info(s.key).instrument_type.value,
                industry=info(s.key).industry,
                mcap_bucket=info(s.key).mcap_bucket,
                value=money(s.value),
                share=_r(s.share),
                funds=[scheme_to_code[f] for f in s.funds],
            )
            for s in result.stocks
        ],
        other=[
            OtherRow(label=k, share=_r(v), value=money(v * result.total / 100))
            for k, v in result.other.items()
        ],
        sectors=_slices(result.sectors),
        fund_sectors={scheme_to_code[k]: _slices(v) for k, v in result.fund_sectors.items()},
        mcap=_slices(result.mcap),
        fund_mcap={scheme_to_code[k]: _slices(v) for k, v in result.fund_mcap.items()},
        dates_differ=len(as_of) > 1,
        has_sample=any(
            isinstance(r["source"], HoldingsSource) and r["source"].is_sample for r in fund_rows
        ),
        bands=BandsOut(low_below=BANDS.low_below, high_above=BANDS.high_above, note=RULE_OF_THUMB),
    )
