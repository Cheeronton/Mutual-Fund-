"""Latest NAV per plan: served from the database, refreshed from mfapi.in at most daily.

mfapi.in updates several times a day, the last run finishing before 06:00 IST. A
cached NAV fetched after the most recent 06:00 IST is fresh; otherwise we ask the
source once and store the answer. If the source is down we serve the cached value
and say it may be out of date; we never make one up.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta, timezone
from decimal import Decimal

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from overlap_api.db.models import Nav, SchemePlan
from overlap_api.sources.mfapi import SOURCE, SchemeMeta, SourceDataError, parse_latest

IST = timezone(timedelta(hours=5, minutes=30))
REFRESH_AT_IST = time(6, 0)

Fetcher = Callable[[int], SchemeMeta | None]


class NavUnavailable(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class NavResult:
    date: date
    nav: Decimal
    source: str
    fetched_at: datetime
    may_be_stale: bool


def last_refresh_cutoff(now: datetime) -> datetime:
    local = now.astimezone(IST)
    cutoff = datetime.combine(local.date(), REFRESH_AT_IST, tzinfo=IST)
    if local < cutoff:
        cutoff -= timedelta(days=1)
    return cutoff.astimezone(UTC)


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def latest_nav(session: Session, plan: SchemePlan, fetch: Fetcher, now: datetime) -> NavResult:
    cached = session.scalars(
        select(Nav).where(Nav.scheme_plan_id == plan.id).order_by(Nav.date.desc()).limit(1)
    ).first()
    if cached is not None and (
        cached.source.upper().startswith("SAMPLE")  # fixtures never refresh from a live source
        or _aware(cached.fetched_at) >= last_refresh_cutoff(now)
    ):
        return NavResult(cached.date, cached.nav, cached.source, _aware(cached.fetched_at), False)

    try:
        meta = fetch(plan.amfi_code)
    except (httpx.HTTPError, SourceDataError, ValueError):
        meta = None
    if meta is not None and meta.nav is not None and meta.nav_date is not None:
        row = session.get(Nav, (plan.id, meta.nav_date))
        if row is None:
            row = Nav(scheme_plan_id=plan.id, date=meta.nav_date, nav=meta.nav, source=SOURCE)
            session.add(row)
        row.nav, row.fetched_at = meta.nav, now
        plan.last_nav_date = max(plan.last_nav_date or meta.nav_date, meta.nav_date)
        session.commit()
        return NavResult(meta.nav_date, meta.nav, SOURCE, now, False)

    if cached is not None:
        return NavResult(cached.date, cached.nav, cached.source, _aware(cached.fetched_at), True)
    raise NavUnavailable(f"No NAV available for scheme code {plan.amfi_code} right now.")


def mfapi_fetcher(base_url: str, user_agent: str, timeout_s: float = 8.0) -> Fetcher:
    def fetch(code: int) -> SchemeMeta | None:
        r = httpx.get(
            f"{base_url}/mf/{code}/latest",
            headers={"User-Agent": user_agent, "Accept": "application/json"},
            timeout=timeout_s,
        )
        if r.status_code != 200:
            return None
        payload = r.json()
        if isinstance(payload, dict) and not payload.get("meta"):
            return None
        return parse_latest(payload)

    return fetch
