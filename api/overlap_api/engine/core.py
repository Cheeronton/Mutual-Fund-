"""Overlap engine (brief §6).

All weights are percentages of a fund's net assets (8.0 means 8%). All ₹ values are
plain rupees. Nothing here touches the database or the network, so every rule is
unit-tested directly; see docs/methodology.md for the worked example.
"""

from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from enum import StrEnum
from itertools import combinations

from overlap_api.instruments import EQUITY_LIKE, InstrumentType

#: Weights may miss 100% by this much (rounding, cash) before a fund is flagged.
WEIGHT_TOLERANCE = 3.0
#: Look-through expands fund-of-fund units at most this many levels deep (§6.7c).
MAX_LOOK_THROUGH_DEPTH = 2

OTHER_LABELS = {
    InstrumentType.CASH_EQUIVALENTS: "Cash, TREPS and net current assets",
    InstrumentType.DERIVATIVES: "Derivatives",
}
UNCLASSIFIED = "Unclassified"


@dataclass(frozen=True, slots=True)
class Position:
    """One row of a fund's disclosed portfolio."""

    name: str
    isin: str | None
    instrument_type: InstrumentType
    weight: float  # % of net assets
    industry: str | None = None
    mcap_bucket: str | None = None  # "Large Cap" | "Mid Cap" | "Small Cap" | None
    issuer_key: str | None = None


@dataclass(frozen=True, slots=True)
class FundInput:
    id: str
    name: str
    positions: tuple[Position, ...]
    is_arbitrage: bool = False


@dataclass(frozen=True, slots=True)
class Options:
    equity_only: bool = False  # §6.7a: rescale equity weights to sum to 100
    issuer_level: bool = False  # §6.7b: match by issuer instead of ISIN
    look_through: bool = False  # §6.7c: expand MF/ETF units into their holdings


#: Finds the portfolio behind an MF/ETF unit ISIN (for look-through), or None.
Resolver = Callable[[str], FundInput | None]


@dataclass(slots=True)
class SecurityInfo:
    key: str
    name: str
    isin: str | None
    instrument_type: InstrumentType
    industry: str | None
    mcap_bucket: str | None


@dataclass(slots=True)
class FundView:
    """A fund's portfolio after the options are applied, ready for matching."""

    id: str
    name: str
    weights: dict[str, float]  # match key -> weight
    other: dict[str, float]  # cash and derivatives, never matched (§6.8)
    info: dict[str, SecurityInfo]
    disclosed_total: float  # raw sum of every row, before any option
    is_arbitrage: bool
    warnings: list[str] = field(default_factory=list)
    unresolved_units: list[str] = field(default_factory=list)  # look-through misses


class Band(StrEnum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"


@dataclass(frozen=True, slots=True)
class Bands:
    """Rule-of-thumb bands for pairwise overlap. Not advice."""

    low_below: float = 20.0
    high_above: float = 40.0


def band_for(overlap: float, bands: Bands = Bands()) -> Band:
    if overlap < bands.low_below:
        return Band.LOW
    if overlap > bands.high_above:
        return Band.HIGH
    return Band.MODERATE


# --------------------------------------------------------------------------- normalise


def _match_key(p: Position, fund_id: str, issuer_level: bool) -> str:
    if issuer_level and p.issuer_key:
        return f"issuer:{p.issuer_key}"
    if p.isin:
        return p.isin
    # No ISIN: keep the row, but it can only ever match itself.
    return f"unmatched:{fund_id}:{' '.join(p.name.lower().split())}"


def normalise(
    fund: FundInput,
    options: Options = Options(),
    resolver: Resolver | None = None,
    *,
    _depth: int = 0,
    _seen: frozenset[str] = frozenset(),
) -> FundView:
    """Turn disclosed rows into match keys and weights.

    - Duplicate rows for the same key are added together.
    - Cash, TREPS, net current assets and derivatives go to `other`, never matched.
    - Look-through replaces MF/ETF units with the underlying fund's holdings, scaled
      by the unit's weight, up to two levels deep. Units it cannot resolve stay as is.
    - Equity-only keeps equity rows and rescales them to add up to 100.
    """
    weights: dict[str, float] = defaultdict(float)
    other: dict[str, float] = defaultdict(float)
    info: dict[str, SecurityInfo] = {}
    unresolved: list[str] = []
    warnings: list[str] = []

    for p in fund.positions:
        if p.instrument_type in OTHER_LABELS:
            other[OTHER_LABELS[p.instrument_type]] += p.weight
            continue
        if (
            options.look_through
            and p.instrument_type is InstrumentType.MF_UNITS
            and p.isin
            and _depth < MAX_LOOK_THROUGH_DEPTH
            and p.isin not in _seen
        ):
            inner = resolver(p.isin) if resolver else None
            if inner is not None:
                sub = normalise(
                    inner,
                    replace(options, equity_only=False),
                    resolver,
                    _depth=_depth + 1,
                    _seen=_seen | {p.isin},
                )
                for k, w in sub.weights.items():
                    weights[k] += p.weight * w / 100
                    info.setdefault(k, sub.info[k])
                for label, w in sub.other.items():
                    other[label] += p.weight * w / 100
                unresolved.extend(sub.unresolved_units)
                continue
            unresolved.append(p.name)
        key = _match_key(p, fund.id, options.issuer_level)
        weights[key] += p.weight
        if key not in info:
            info[key] = SecurityInfo(
                key=key,
                name=p.name,
                isin=None if key.startswith("issuer:") else p.isin,
                instrument_type=p.instrument_type,
                industry=p.industry,
                mcap_bucket=p.mcap_bucket,
            )

    disclosed = sum(p.weight for p in fund.positions)
    if _depth == 0 and abs(disclosed - 100) > WEIGHT_TOLERANCE:
        warnings.append(f"Disclosed weights add up to {disclosed:.1f}%, not 100%.")

    result_weights = {k: w for k, w in weights.items() if w > 0}
    result_other = dict(other)
    if options.equity_only and _depth == 0:
        equity = {k: w for k, w in result_weights.items() if info[k].instrument_type in EQUITY_LIKE}
        total = sum(equity.values())
        if total > 0:
            result_weights = {k: w * 100 / total for k, w in equity.items()}
        else:
            result_weights = {}
            warnings.append("No equity holdings to rescale.")
        result_other = {}

    return FundView(
        id=fund.id,
        name=fund.name,
        weights=result_weights,
        other=result_other,
        info={k: info[k] for k in result_weights},
        disclosed_total=disclosed,
        is_arbitrage=fund.is_arbitrage,
        warnings=warnings,
        unresolved_units=unresolved,
    )


# ----------------------------------------------------------------------------- pairs


@dataclass(frozen=True, slots=True)
class CommonRow:
    key: str
    weight_a: float
    weight_b: float
    contribution: float  # min(weight_a, weight_b)


@dataclass(frozen=True, slots=True)
class PairResult:
    a: str
    b: str
    overlap: float  # O(A,B)
    a_in_b: float  # D(A→B): % of A in stocks B also owns
    b_in_a: float  # D(B→A)
    common_count: int
    jaccard: float
    common: tuple[CommonRow, ...]
    only_a: tuple[str, ...]  # keys, largest weight first
    only_b: tuple[str, ...]


def pairwise(a: FundView, b: FundView) -> PairResult:
    """§6.1-6.3 for one pair of funds."""
    shared = a.weights.keys() & b.weights.keys()
    union = a.weights.keys() | b.weights.keys()
    common = sorted(
        (CommonRow(k, a.weights[k], b.weights[k], min(a.weights[k], b.weights[k])) for k in shared),
        key=lambda r: (-r.contribution, r.key),
    )
    return PairResult(
        a=a.id,
        b=b.id,
        overlap=sum(r.contribution for r in common),
        a_in_b=sum(r.weight_a for r in common),
        b_in_a=sum(r.weight_b for r in common),
        common_count=len(common),
        jaccard=len(shared) / len(union) if union else 0.0,
        common=tuple(common),
        only_a=tuple(sorted(a.weights.keys() - shared, key=lambda k: (-a.weights[k], k))),
        only_b=tuple(sorted(b.weights.keys() - shared, key=lambda k: (-b.weights[k], k))),
    )


# ------------------------------------------------------------------------- portfolio


@dataclass(frozen=True, slots=True)
class StockExposure:
    key: str
    value: float  # E(s), in the same unit as the amounts
    share: float  # % of the whole portfolio
    funds: tuple[str, ...]  # ids of the funds that hold it


@dataclass(frozen=True, slots=True)
class Analysis:
    funds: tuple[FundView, ...]
    values: tuple[float, ...]  # V(f) used, in input order
    total: float
    assume_equal: bool
    pairs: tuple[PairResult, ...]
    stocks: tuple[StockExposure, ...]  # largest exposure first
    other: dict[str, float]  # label -> % of portfolio
    info: dict[str, SecurityInfo]
    shared_exposure: float  # §6.5, %
    unique_stocks: int
    top10_share: float  # %
    hhi: float  # as a fraction
    effective_stocks: float | None
    highest_pair: PairResult | None
    sectors: dict[str, float]  # industry -> % of portfolio
    fund_sectors: dict[str, dict[str, float]]  # fund id -> industry -> % of fund
    mcap: dict[str, float]  # bucket -> % of portfolio
    fund_mcap: dict[str, dict[str, float]]


def _equal_needed(amounts: Sequence[float | None] | None, n: int) -> bool:
    if amounts is None:
        return True
    if len(amounts) != n:
        raise ValueError("Give one amount per fund.")
    return any(a is None for a in amounts) or sum(a or 0 for a in amounts) <= 0


def analyse(
    funds: Sequence[FundInput],
    amounts: Sequence[float | None] | None = None,
    options: Options = Options(),
    resolver: Resolver | None = None,
) -> Analysis:
    """Everything the dashboard needs for one portfolio (§6.1-6.9).

    If any amount is missing, every fund gets an equal amount and `assume_equal`
    is set so the UI can say so (§6.9).
    """
    if len({f.id for f in funds}) != len(funds):
        raise ValueError("Each fund may appear only once.")
    for a in amounts or ():
        if a is not None and a < 0:
            raise ValueError("Amounts cannot be negative.")
    views = tuple(normalise(f, options, resolver) for f in funds)
    assume_equal = _equal_needed(amounts, len(funds))
    values = (
        tuple(1.0 for _ in funds) if assume_equal else tuple(float(a or 0) for a in amounts or ())
    )
    total = sum(values)

    exposure: dict[str, float] = defaultdict(float)
    holders: dict[str, list[str]] = defaultdict(list)
    other: dict[str, float] = defaultdict(float)
    info: dict[str, SecurityInfo] = {}
    for v, value in zip(views, values, strict=True):
        for k, w in v.weights.items():
            exposure[k] += value * w / 100
            holders[k].append(v.id)
            info.setdefault(k, v.info[k])
        for label, w in v.other.items():
            other[label] += value * w / 100

    def pct(x: float) -> float:
        return x * 100 / total if total else 0.0

    stocks = tuple(
        sorted(
            (StockExposure(k, e, pct(e), tuple(holders[k])) for k, e in exposure.items()),
            key=lambda s: (-s.value, s.key),
        )
    )
    shares = [s.share / 100 for s in stocks]
    hhi = sum(x * x for x in shares)

    pairs = tuple(pairwise(a, b) for a, b in combinations(views, 2))
    highest = max(pairs, key=lambda p: p.overlap, default=None)

    sectors: dict[str, float] = defaultdict(float)
    mcap: dict[str, float] = defaultdict(float)
    for s in stocks:
        sectors[info[s.key].industry or UNCLASSIFIED] += s.share
        mcap[_bucket(info[s.key])] += s.share

    return Analysis(
        funds=views,
        values=values,
        total=total,
        assume_equal=assume_equal,
        pairs=pairs,
        stocks=stocks,
        other={k: pct(v) for k, v in other.items()},
        info=info,
        shared_exposure=sum(s.share for s in stocks if len(s.funds) >= 2),
        unique_stocks=len(stocks),
        top10_share=sum(s.share for s in stocks[:10]),
        hhi=hhi,
        effective_stocks=1 / hhi if hhi > 0 else None,
        highest_pair=highest,
        sectors=_sorted(sectors),
        fund_sectors={v.id: _fund_split(v, lambda i: i.industry or UNCLASSIFIED) for v in views},
        mcap=_sorted(mcap),
        fund_mcap={v.id: _fund_split(v, _bucket) for v in views},
    )


def _bucket(i: SecurityInfo) -> str:
    if i.instrument_type not in EQUITY_LIKE:
        return "Not equity"
    return i.mcap_bucket or "Unclassified"


def _fund_split(v: FundView, label: Callable[[SecurityInfo], str]) -> dict[str, float]:
    out: dict[str, float] = defaultdict(float)
    for k, w in v.weights.items():
        out[label(v.info[k])] += w
    return _sorted(out)


def _sorted(d: dict[str, float]) -> dict[str, float]:
    return dict(sorted(d.items(), key=lambda kv: (-kv[1], kv[0])))
