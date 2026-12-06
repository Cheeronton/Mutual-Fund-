"""Parsing for mfapi.in responses, shared by the API and the pipeline.

https://www.mfapi.in/docs/ (free, no key; asks clients to cache responses).
"""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

SOURCE = "mfapi.in"


class SourceDataError(ValueError):
    """The source answered, but not in the shape we rely on."""


@dataclass(frozen=True, slots=True)
class ListedScheme:
    code: int
    name: str
    isin_growth: str | None
    isin_idcw: str | None


@dataclass(frozen=True, slots=True)
class SchemeMeta:
    code: int
    name: str
    fund_house: str
    scheme_type: str | None
    scheme_category: str | None
    isin_growth: str | None
    isin_idcw: str | None
    nav_date: date | None
    nav: Decimal | None


def _isin(v: object) -> str | None:
    if isinstance(v, str) and len(v.strip()) == 12:
        return v.strip().upper()
    return None


def parse_list(payload: object) -> list[ListedScheme]:
    if not isinstance(payload, list):
        raise SourceDataError("scheme list is not a JSON array")
    out: list[ListedScheme] = []
    for row in payload:
        if not isinstance(row, dict) or not isinstance(row.get("schemeCode"), int):
            raise SourceDataError(f"unexpected row in scheme list: {row!r:.200}")
        out.append(
            ListedScheme(
                code=row["schemeCode"],
                name=str(row.get("schemeName") or "").strip(),
                isin_growth=_isin(row.get("isinGrowth")),
                isin_idcw=_isin(row.get("isinDivReinvestment")),
            )
        )
    return out


def parse_nav_date(s: str) -> date:
    return datetime.strptime(s, "%d-%m-%Y").date()


def parse_latest(payload: object) -> SchemeMeta:
    if not isinstance(payload, dict) or not isinstance(payload.get("meta"), dict):
        raise SourceDataError("latest-NAV response has no meta object")
    meta = payload["meta"]
    code = meta.get("scheme_code")
    if not isinstance(code, int):
        raise SourceDataError("meta.scheme_code missing")
    nav_date: date | None = None
    nav: Decimal | None = None
    data = payload.get("data")
    if isinstance(data, list) and data and isinstance(data[0], dict):
        try:
            nav_date = parse_nav_date(str(data[0]["date"]))
            nav = Decimal(str(data[0]["nav"]))
        except (KeyError, ValueError, InvalidOperation):
            nav_date, nav = None, None
        if nav is not None and nav <= 0:
            nav_date, nav = None, None
    return SchemeMeta(
        code=code,
        name=str(meta.get("scheme_name") or "").strip(),
        fund_house=str(meta.get("fund_house") or "").strip(),
        scheme_type=(meta.get("scheme_type") or None),
        scheme_category=(meta.get("scheme_category") or None),
        isin_growth=_isin(meta.get("isin_growth")),
        isin_idcw=_isin(meta.get("isin_div_reinvestment")),
        nav_date=nav_date,
        nav=nav,
    )
