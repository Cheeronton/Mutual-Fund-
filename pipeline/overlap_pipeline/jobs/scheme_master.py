"""Daily scheme master refresh from mfapi.in.

1. Fetch the full scheme list. Refuse it if it is much smaller than last time
   (mfapi once served a stale list missing every scheme above code 131397).
2. Record every plan that has an ISIN (legacy plans without ISINs are ignored).
3. For new plans, and a rolling slice of known ones, read fund house, SEBI
   category and latest NAV from /mf/{code}/latest.
4. Group plans into parent schemes by fund house + normalised base name.
5. Write a mapping report listing anything that needs a human look.
"""

import json
import math
from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import yaml
from overlap_api.db.models import (
    Amc,
    DataRefresh,
    Nav,
    OptionType,
    PlanType,
    Scheme,
    SchemePlan,
)
from sqlalchemy import select
from sqlalchemy.orm import Session

from overlap_pipeline.schemes.categories import classify
from overlap_pipeline.schemes.naming import name_key, parse_plan_name, slugify
from overlap_pipeline.sources.mfapi import SOURCE, MfapiClient, SchemeMeta

KIND = "scheme_master"
ACTIVE_WITHIN_DAYS = 30
MIN_LIST_SIZE = 1000


class ListRejected(RuntimeError):
    """The scheme list looks incomplete; nothing was changed."""


@dataclass
class Overrides:
    """Manual fixes from mappings/plan_overrides.yaml, keyed by AMFI code."""

    base_name: dict[int, str] = field(default_factory=dict)

    @classmethod
    def load(cls, path: Path) -> "Overrides":
        if not path.exists():
            return cls()
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        rows = data.get("overrides") or []
        return cls(base_name={int(r["amfi_code"]): str(r["scheme_name"]) for r in rows})


@dataclass
class RunSummary:
    listed: int = 0
    with_isin: int = 0
    new_plans: int = 0
    meta_checked: int = 0
    not_found: int = 0
    unlisted: int = 0
    active_plans: int = 0
    active_schemes: int = 0
    pending_meta: int = 0


def _now() -> datetime:
    return datetime.now(UTC)


def _previous_list_size(session: Session) -> int | None:
    row = session.scalars(
        select(DataRefresh)
        .where(DataRefresh.kind == KIND, DataRefresh.status == "ok")
        .order_by(DataRefresh.started_at.desc())
        .limit(1)
    ).first()
    return row.items if row else None


def _get_amc(session: Session, name: str, cache: dict[str, Amc]) -> Amc:
    if name in cache:
        return cache[name]
    amc = session.scalars(select(Amc).where(Amc.name == name)).first()
    if amc is None:
        amc = Amc(name=name, slug=slugify(name))
        session.add(amc)
        session.flush()
    cache[name] = amc
    return amc


def _unique_slug(session: Session, base: str, amc: Amc) -> str:
    slug = slugify(base)
    if session.scalars(select(Scheme.id).where(Scheme.slug == slug)).first() is None:
        return slug
    return f"{slug}-{amc.slug}"[:320]


def _apply_meta(
    session: Session,
    plan: SchemePlan,
    meta: SchemeMeta,
    overrides: Overrides,
    today: date,
    amc_cache: dict[str, Amc],
) -> None:
    now = _now()
    plan.meta_checked_at = now
    plan.name_raw = meta.name or plan.name_raw
    plan.isin_growth = meta.isin_growth or plan.isin_growth
    plan.isin_idcw = meta.isin_idcw or plan.isin_idcw
    plan.mapping_issue = None

    parsed = parse_plan_name(plan.name_raw)
    plan.plan = PlanType(parsed.plan) if parsed.plan else None
    plan.option = OptionType(parsed.option) if parsed.option else None
    base = overrides.base_name.get(plan.amfi_code, parsed.base)

    if meta.nav_date is not None and meta.nav is not None:
        plan.last_nav_date = meta.nav_date
        existing = session.get(Nav, (plan.id, meta.nav_date))
        if existing is None:
            session.add(
                Nav(
                    scheme_plan_id=plan.id,
                    date=meta.nav_date,
                    nav=meta.nav,
                    source=SOURCE,
                    fetched_at=now,
                )
            )
        else:
            existing.nav, existing.fetched_at = meta.nav, now
    plan.is_active = (
        plan.last_nav_date is not None
        and plan.last_nav_date >= today - timedelta(days=ACTIVE_WITHIN_DAYS)
        and (meta.scheme_type or "").lower().startswith("open ended")
    )

    if not meta.fund_house:
        plan.scheme_id = None
        plan.mapping_issue = "source gives no fund house"
        return

    amc = _get_amc(session, meta.fund_house, amc_cache)
    key = name_key(base)
    scheme = session.scalars(
        select(Scheme).where(Scheme.amc_id == amc.id, Scheme.name_key == key)
    ).first()
    info = classify(meta.scheme_category, base)
    if scheme is None:
        scheme = Scheme(
            amc_id=amc.id,
            name=base,
            name_key=key,
            slug=_unique_slug(session, base, amc),
        )
        session.add(scheme)
        session.flush()
    elif scheme.sub_category and info.sub_category and scheme.sub_category != info.sub_category:
        plan.mapping_issue = (
            f"category differs from parent: {meta.scheme_category!r} vs "
            f"{scheme.category} - {scheme.sub_category}"
        )
    # The latest active plan's view of the category wins (categories change over time).
    if plan.is_active or scheme.category is None:
        scheme.category, scheme.sub_category = info.category, info.sub_category
        scheme.scheme_type = meta.scheme_type
        scheme.asset_class = info.asset_class
        scheme.is_equity_oriented = info.is_equity_oriented
    plan.scheme_id = scheme.id


def run(
    session: Session,
    client: MfapiClient,
    *,
    today: date | None = None,
    overrides: Overrides | None = None,
    max_meta: int | None = None,
    rolling_fraction: float = 1 / 30,
    min_ratio: float = 0.9,
    report_path: Path | None = None,
    progress: bool = False,
) -> RunSummary:
    today = today or date.today()
    overrides = overrides or Overrides()
    summary = RunSummary()
    refresh = DataRefresh(
        kind=KIND,
        source=f"{SOURCE} /mf + /mf/{{code}}/latest",
        started_at=_now(),
        status="running",
    )
    session.add(refresh)
    session.commit()

    try:
        listed, digest = client.list_schemes()
        summary.listed = len(listed)
        previous = _previous_list_size(session)
        if len(listed) < MIN_LIST_SIZE or (previous and len(listed) < previous * min_ratio):
            raise ListRejected(
                f"scheme list has {len(listed)} entries (last good run: {previous}); "
                "looks incomplete, so nothing was changed"
            )

        by_code = {s.code: s for s in listed if s.isin_growth or s.isin_idcw}
        summary.with_isin = len(by_code)
        existing = {p.amfi_code: p for p in session.scalars(select(SchemePlan))}
        for code, s in by_code.items():
            plan = existing.get(code)
            if plan is None:
                plan = SchemePlan(
                    amfi_code=code,
                    name_raw=s.name,
                    isin_growth=s.isin_growth,
                    isin_idcw=s.isin_idcw,
                    is_active=False,
                )
                session.add(plan)
                existing[code] = plan
                summary.new_plans += 1
            else:
                plan.name_raw = s.name or plan.name_raw
        for code, plan in existing.items():
            if code not in by_code and plan.is_active:
                plan.is_active = False
                plan.mapping_issue = "no longer in the source's scheme list"
                summary.unlisted += 1
        session.commit()

        never = [
            p for p in existing.values() if p.meta_checked_at is None and p.amfi_code in by_code
        ]
        known_active = sorted(
            (p for p in existing.values() if p.meta_checked_at is not None and p.is_active),
            key=lambda p: p.meta_checked_at or datetime.min.replace(tzinfo=UTC),
        )
        rolling = known_active[: math.ceil(len(known_active) * rolling_fraction)]
        queue = sorted(never, key=lambda p: -p.amfi_code) + rolling
        if max_meta is not None:
            summary.pending_meta = max(0, len(queue) - max_meta)
            queue = queue[:max_meta]

        amc_cache: dict[str, Amc] = {}
        for i, plan in enumerate(queue, 1):
            meta = client.latest(plan.amfi_code)
            if meta is None:
                plan.is_active = False
                plan.meta_checked_at = _now()
                plan.mapping_issue = "not found at source"
                summary.not_found += 1
            else:
                _apply_meta(session, plan, meta, overrides, today, amc_cache)
            summary.meta_checked += 1
            if i % 100 == 0:
                session.commit()
                if progress:
                    print(f"  metadata {i}/{len(queue)}", flush=True)
        session.commit()

        _refresh_scheme_activity(session)
        summary.active_plans = len(
            session.scalars(select(SchemePlan.id).where(SchemePlan.is_active)).all()
        )
        summary.active_schemes = len(
            session.scalars(select(Scheme.id).where(Scheme.is_active)).all()
        )
        if report_path is not None:
            write_report(session, report_path, summary, digest)
    except Exception as e:
        session.rollback()
        refresh.status = "rejected" if isinstance(e, ListRejected) else "failed"
        refresh.finished_at = _now()
        refresh.items = summary.listed or None
        refresh.notes = f"{type(e).__name__}: {e}"
        session.add(refresh)
        session.commit()
        raise

    refresh.status = "ok"
    refresh.finished_at = _now()
    refresh.items = summary.listed
    refresh.notes = json.dumps({**summary.__dict__, "list_sha256": digest})
    session.commit()
    return summary


def _refresh_scheme_activity(session: Session) -> None:
    for scheme in session.scalars(select(Scheme)):
        scheme.is_active = any(p.is_active for p in scheme.plans)
    session.commit()


def write_report(session: Session, path: Path, summary: RunSummary, digest: str) -> None:
    issues = session.scalars(
        select(SchemePlan)
        .where(SchemePlan.mapping_issue.is_not(None), SchemePlan.is_active)
        .order_by(SchemePlan.amfi_code)
    ).all()
    unlabelled = session.scalars(
        select(SchemePlan)
        .where(
            SchemePlan.is_active,
            SchemePlan.scheme_id.is_not(None),
            (SchemePlan.plan.is_(None)) | (SchemePlan.option.is_(None)),
        )
        .order_by(SchemePlan.amfi_code)
    ).all()
    plan_counts = Counter(
        p.scheme_id for p in session.scalars(select(SchemePlan).where(SchemePlan.is_active))
    )
    crowded = [
        (session.get(Scheme, sid), n) for sid, n in plan_counts.most_common() if sid and n > 8
    ]

    _now = datetime.now(UTC)
    lines = [
        "# Scheme mapping report",
        "",
        f"Generated {_now.day} {_now:%b %Y %H:%M} UTC from mfapi.in "
        f"(scheme list SHA-256 `{digest[:16]}…`).",
        "",
        "| | |",
        "|---|---|",
        *(f"| {k.replace('_', ' ')} | {v:,} |" for k, v in summary.__dict__.items()),
        "",
        "Fix wrong groupings in `pipeline/mappings/plan_overrides.yaml`.",
        "",
        f"## Active plans with a mapping issue ({len(issues)})",
        "",
    ]
    lines += [f"- `{p.amfi_code}` {p.name_raw}: {p.mapping_issue}" for p in issues] or ["None."]
    lines += [
        "",
        f"## Active plans whose plan or option could not be read ({len(unlabelled)})",
        "",
    ]
    lines += [
        f"- `{p.amfi_code}` {p.name_raw} (plan: {p.plan or '?'}, option: {p.option or '?'})"
        for p in unlabelled
    ] or ["None."]
    lines += [
        "",
        f"## Parent schemes with more than 8 active plans ({len(crowded)})",
        "",
    ]
    lines += [f"- {s.name} ({n} plans)" for s, n in crowded if s] or ["None."]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
