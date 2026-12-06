"""Loads the search index from the database and keeps it fresh."""

import time
from dataclasses import dataclass
from datetime import datetime
from threading import Lock

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from overlap_api.db.models import DataRefresh, Scheme
from overlap_api.funds.search import PlanEntry, SchemeEntry, SearchIndex, make_entry

INDEX_TTL_S = 300.0


def load_index(session: Session) -> SearchIndex:
    schemes = session.scalars(
        select(Scheme)
        .where(Scheme.is_active)
        .options(selectinload(Scheme.amc), selectinload(Scheme.plans))
    ).all()
    entries: list[SchemeEntry] = []
    for s in schemes:
        plans = tuple(
            PlanEntry(
                p.amfi_code,
                p.plan.value if p.plan else None,
                p.option.value if p.option else None,
                p.is_active,
            )
            for p in sorted(s.plans, key=lambda p: p.amfi_code)
        )
        if not plans:
            continue
        entries.append(
            make_entry(
                id=s.id,
                slug=s.slug,
                name=s.name,
                amc=s.amc.name,
                category=s.category,
                sub_category=s.sub_category,
                asset_class=s.asset_class.value,
                is_equity_oriented=s.is_equity_oriented,
                plans=plans,
            )
        )
    return SearchIndex(entries)


@dataclass
class _Cached:
    index: SearchIndex | None = None
    loaded_at: float = -1e9


class IndexCache:
    def __init__(self, ttl_s: float = INDEX_TTL_S) -> None:
        self.ttl_s = ttl_s
        self._c = _Cached()
        self._lock = Lock()

    def get(self, session: Session) -> SearchIndex:
        now = time.monotonic()
        c = self._c
        if c.index is None or now - c.loaded_at > self.ttl_s:
            with self._lock:
                c = self._c
                if c.index is None or now - c.loaded_at > self.ttl_s:
                    c = _Cached(load_index(session), now)
                    self._c = c
        index = c.index
        if index is None:  # pragma: no cover - load_index always returns an index
            raise RuntimeError("search index failed to load")
        return index

    def clear(self) -> None:
        self._c = _Cached()


def last_master_refresh(session: Session) -> tuple[datetime, str] | None:
    row = session.scalars(
        select(DataRefresh)
        .where(DataRefresh.kind == "scheme_master", DataRefresh.status == "ok")
        .order_by(DataRefresh.finished_at.desc())
        .limit(1)
    ).first()
    if row is None or row.finished_at is None:
        return None
    return row.finished_at, row.source
