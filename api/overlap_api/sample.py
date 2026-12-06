"""Load the SAMPLE fixture funds and portfolios into a database.

Reads fixtures/sample/schemes.json (funds, plans, NAVs) and
fixtures/sample/holdings.json (monthly portfolios, from make_holdings.py).

For development and tests only. Everything loaded here is recorded with the source
"SAMPLE fixtures" so the UI labels it SAMPLE.

    python -m overlap_api.sample [--database-url URL]
"""

import argparse
import json
import re
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy import Engine
from sqlalchemy.orm import Session

from overlap_api.config import get_settings
from overlap_api.db.models import (
    Amc,
    AssetClass,
    Base,
    DataRefresh,
    Holding,
    Nav,
    OptionType,
    PlanType,
    PortfolioSnapshot,
    Scheme,
    SchemePlan,
    Security,
    SnapshotStatus,
)
from overlap_api.db.session import make_engine

SAMPLE_SOURCE = "SAMPLE fixtures"
FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "sample"
FIXTURE = FIXTURES / "schemes.json"
HOLDINGS = FIXTURES / "holdings.json"

_ASSET = {
    "Equity Scheme": AssetClass.EQUITY,
    "Hybrid Scheme": AssetClass.HYBRID,
    "Debt Scheme": AssetClass.DEBT,
    "Other Scheme": AssetClass.INDEX_EQUITY,
}


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def load_sample(engine: Engine, fixture: Path = FIXTURE, holdings: Path | None = HOLDINGS) -> None:
    data = json.loads(fixture.read_text(encoding="utf-8"))
    as_of = date.fromisoformat(data["as_of"])
    now = datetime.now(UTC)
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        for a in data["amcs"]:
            amc = Amc(name=a["name"], slug=_slug(a["name"]))
            s.add(amc)
            s.flush()
            for sch in a["schemes"]:
                cat, _, sub = sch["category"].partition(" - ")
                ac = _ASSET.get(cat, AssetClass.OTHER)
                scheme = Scheme(
                    amc_id=amc.id,
                    name=sch["name"],
                    name_key=_slug(sch["name"]).replace("-", " "),
                    slug=_slug(sch["name"]),
                    category=cat,
                    sub_category=sub or None,
                    scheme_type="Open Ended Schemes",
                    asset_class=ac,
                    is_equity_oriented=ac in {AssetClass.EQUITY, AssetClass.INDEX_EQUITY}
                    or "Balanced Advantage" in sub,
                    is_active=True,
                )
                s.add(scheme)
                s.flush()
                for p in sch["plans"]:
                    plan = SchemePlan(
                        scheme_id=scheme.id,
                        amfi_code=p["code"],
                        name_raw=f"{sch['name']} - {p['plan'].title()} Plan - {p['option'].upper() if p['option'] == 'idcw' else 'Growth'}",
                        isin_growth=p.get("isin_growth"),
                        plan=PlanType(p["plan"]),
                        option=OptionType(p["option"]),
                        is_active=True,
                        last_nav_date=as_of,
                        meta_checked_at=now,
                    )
                    s.add(plan)
                    s.flush()
                    s.add(
                        Nav(
                            scheme_plan_id=plan.id,
                            date=as_of,
                            nav=Decimal(p["nav"]),
                            source=SAMPLE_SOURCE,
                            fetched_at=now,
                        )
                    )
        if holdings is not None:
            _load_holdings(s, holdings)
        s.add(
            DataRefresh(
                kind="scheme_master",
                source=SAMPLE_SOURCE,
                started_at=now,
                finished_at=now,
                status="ok",
                items=sum(len(x["plans"]) for a in data["amcs"] for x in a["schemes"]),
            )
        )
        s.commit()


def _load_holdings(s: Session, path: Path) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    securities: dict[str, Security] = {}
    for sec in data["securities"]:
        row = Security(
            isin=sec["isin"],
            name=sec["name"],
            issuer_key=sec["issuer_key"],
            instrument_type=sec["instrument_type"],
            industry=sec["industry"],
            mcap_bucket=sec["mcap_bucket"],
            mcap_list_version="SAMPLE" if sec["mcap_bucket"] else None,
        )
        s.add(row)
        securities[sec["isin"]] = row
    s.flush()
    schemes = {sc.name: sc for sc in s.query(Scheme).all()}
    for snap in data["snapshots"]:
        snapshot = PortfolioSnapshot(
            scheme_id=schemes[snap["scheme"]].id,
            as_of_date=date.fromisoformat(snap["as_of"]),
            aum_cr=Decimal(str(snap["aum_cr"])),
            source_name=SAMPLE_SOURCE,
            status=SnapshotStatus.PUBLISHED,
        )
        for h in snap["holdings"]:
            pct = Decimal(str(h["pct"]))
            sec_row = securities.get(h["isin"]) if "isin" in h else None
            snapshot.holdings.append(
                Holding(
                    security_id=sec_row.id if sec_row else None,
                    name_raw=sec_row.name if sec_row else h["name"],
                    instrument_type=sec_row.instrument_type if sec_row else h["instrument_type"],
                    pct_net_assets=pct,
                    # ₹ lakh: weight * AUM (₹ crore = 100 lakh) / 100
                    market_value_lakh=pct * snapshot.aum_cr if snapshot.aum_cr else None,
                )
            )
        s.add(snapshot)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--database-url", default=None)
    args = p.parse_args()
    url = args.database_url or get_settings().database_url
    load_sample(make_engine(url))
    print(f"Loaded SAMPLE funds into {url}")


if __name__ == "__main__":
    main()
