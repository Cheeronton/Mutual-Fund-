"""Read the latest published portfolio of each scheme as engine input."""

from collections import OrderedDict
from dataclasses import dataclass
from threading import Lock

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from overlap_api.db.models import (
    Holding,
    PortfolioSnapshot,
    Scheme,
    SchemePlan,
    SnapshotStatus,
)
from overlap_api.engine import FundInput, Position, Resolver
from overlap_api.instruments import InstrumentType


@dataclass(frozen=True, slots=True)
class SnapshotMeta:
    id: int
    as_of_date: str  # ISO date
    source_name: str
    source_url: str | None
    aum_cr: float | None


class PortfolioCache:
    """Snapshots never change once published, so their engine input is cached by id."""

    def __init__(self, max_items: int = 512) -> None:
        self._items: OrderedDict[int, tuple[Position, ...]] = OrderedDict()
        self._max = max_items
        self._lock = Lock()

    def get(self, session: Session, snapshot_id: int) -> tuple[Position, ...]:
        with self._lock:
            hit = self._items.get(snapshot_id)
            if hit is not None:
                self._items.move_to_end(snapshot_id)
                return hit
        positions = _positions(session, snapshot_id)
        with self._lock:
            self._items[snapshot_id] = positions
            while len(self._items) > self._max:
                self._items.popitem(last=False)
        return positions


def _positions(session: Session, snapshot_id: int) -> tuple[Position, ...]:
    rows = session.scalars(
        select(Holding)
        .where(Holding.snapshot_id == snapshot_id)
        .options(joinedload(Holding.security))
        .order_by(Holding.id)
    ).all()
    out = []
    for h in rows:
        sec = h.security
        out.append(
            Position(
                name=sec.name if sec else h.name_raw,
                isin=sec.isin if sec else None,
                instrument_type=InstrumentType(h.instrument_type),
                weight=float(h.pct_net_assets),
                industry=sec.industry if sec else None,
                mcap_bucket=sec.mcap_bucket if sec else None,
                issuer_key=sec.issuer_key if sec else None,
            )
        )
    return tuple(out)


def latest_snapshot(session: Session, scheme_id: int) -> PortfolioSnapshot | None:
    latest = (
        select(func.max(PortfolioSnapshot.as_of_date))
        .where(
            PortfolioSnapshot.scheme_id == scheme_id,
            PortfolioSnapshot.status == SnapshotStatus.PUBLISHED,
        )
        .scalar_subquery()
    )
    return session.scalars(
        select(PortfolioSnapshot).where(
            PortfolioSnapshot.scheme_id == scheme_id,
            PortfolioSnapshot.status == SnapshotStatus.PUBLISHED,
            PortfolioSnapshot.as_of_date == latest,
        )
    ).first()


def snapshot_meta(s: PortfolioSnapshot) -> SnapshotMeta:
    return SnapshotMeta(
        id=s.id,
        as_of_date=s.as_of_date.isoformat(),
        source_name=s.source_name,
        source_url=s.source_url,
        aum_cr=float(s.aum_cr) if s.aum_cr is not None else None,
    )


def is_arbitrage(scheme: Scheme) -> bool:
    return "arbitrage" in (scheme.sub_category or "").lower()


def fund_input(
    scheme: Scheme, snapshot: PortfolioSnapshot, positions: tuple[Position, ...]
) -> FundInput:
    return FundInput(
        id=str(scheme.id),
        name=scheme.name,
        positions=positions,
        is_arbitrage=is_arbitrage(scheme),
    )


def make_resolver(session: Session, cache: PortfolioCache) -> Resolver:
    """Find the fund behind an MF/ETF unit ISIN through its plans' ISINs."""
    memo: dict[str, FundInput | None] = {}

    def resolve(isin: str) -> FundInput | None:
        if isin in memo:
            return memo[isin]
        plan = session.scalars(
            select(SchemePlan).where(
                or_(SchemePlan.isin_growth == isin, SchemePlan.isin_idcw == isin),
                SchemePlan.scheme_id.is_not(None),
            )
        ).first()
        result = None
        if plan is not None and plan.scheme is not None:
            snap = latest_snapshot(session, plan.scheme.id)
            if snap is not None:
                result = fund_input(plan.scheme, snap, cache.get(session, snap.id))
        memo[isin] = result
        return result

    return resolve
