"""Map the source's SEBI category text onto search groups.

The category text is kept exactly as published for display. The source currently
mixes two naming sets (for example "Equity Scheme - Large Cap Fund" and
"Equity Schemes - Large Cap Fund"); both map to the same group here.
"""

import re
from dataclasses import dataclass

from overlap_api.db.models import AssetClass

_DEBT_WORDS = re.compile(
    r"\b(sdl|g-?sec|gilt|bond|crisil[- ]ibx|nifty ibx|psu|debt|treasury|t-?bill|liquid|"
    r"money market|overnight|corporate|aaa|maturity|target)\b",
    re.I,
)
_COMMODITY_WORDS = re.compile(r"\b(gold|silver)\b", re.I)

# Hybrid sub-categories that hold mostly equity (≥65% gross equity under SEBI rules).
_EQUITY_ORIENTED_HYBRIDS = re.compile(
    r"aggressive hybrid|arbitrage|equity savings|balanced advantage|dynamic asset allocation",
    re.I,
)


@dataclass(frozen=True, slots=True)
class CategoryInfo:
    category: str | None
    sub_category: str | None
    asset_class: AssetClass
    is_equity_oriented: bool


def split_category(raw: str | None) -> tuple[str | None, str | None]:
    if not raw:
        return None, None
    head, sep, tail = raw.partition(" - ")
    return (head.strip(), tail.strip()) if sep else (raw.strip(), None)


def classify(raw_category: str | None, scheme_name: str) -> CategoryInfo:
    category, sub = split_category(raw_category)
    head = (category or "").lower()
    tail = (sub or "").lower()
    name = scheme_name

    if head.startswith("equity scheme"):
        ac = AssetClass.EQUITY
    elif head.startswith("hybrid scheme"):
        ac = AssetClass.HYBRID
    elif head.startswith(("debt scheme", "income/debt", "income", "gilt", "money market")):
        ac = AssetClass.DEBT
    elif "fund of fund" in head or "fof" in tail or "fund of fund" in tail:
        ac = AssetClass.FOF
    elif head.startswith(("solution oriented", "children", "life cycle")) or "retirement" in tail:
        ac = AssetClass.SOLUTION
    elif "index fund" in head or "index fund" in tail:
        if "debt" in tail or "hybrid" in tail or _DEBT_WORDS.search(name):
            ac = AssetClass.OTHER
        else:
            ac = AssetClass.INDEX_EQUITY
    elif "etf" in head or "etf" in tail:
        if "equity etf" in tail or not (
            _DEBT_WORDS.search(name) or _COMMODITY_WORDS.search(name) or "debt" in tail
        ):
            ac = AssetClass.ETF_EQUITY if "overseas" not in tail else AssetClass.OTHER
        else:
            ac = AssetClass.OTHER
    else:
        ac = AssetClass.OTHER

    equity_oriented = ac in {
        AssetClass.EQUITY,
        AssetClass.INDEX_EQUITY,
        AssetClass.ETF_EQUITY,
    } or (ac is AssetClass.HYBRID and bool(_EQUITY_ORIENTED_HYBRIDS.search(tail)))
    return CategoryInfo(category, sub, ac, equity_oriented)


SEARCHABLE_BY_DEFAULT = frozenset(
    {
        AssetClass.EQUITY,
        AssetClass.HYBRID,
        AssetClass.INDEX_EQUITY,
        AssetClass.ETF_EQUITY,
    }
)
