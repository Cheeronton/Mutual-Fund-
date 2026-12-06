"""Split a plan's name into its parent scheme name, plan (direct/regular) and option.

All plans and options of a scheme share one portfolio, so overlap is computed per
parent scheme. Names in the source are inconsistent; anything these rules get wrong
is fixed in mappings/plan_overrides.yaml and shows up in the mapping report.
"""

import re
import unicodedata
from dataclasses import dataclass
from typing import Literal

Plan = Literal["direct", "regular"]
Option = Literal["growth", "idcw"]

_DASHES = re.compile("[\u2010-\u2015\u2212]")
_DIRECT = re.compile(r"\bdirect\b", re.I)
_REGULAR = re.compile(r"\b(regular|retail|institutional|non[- ]?direct)\b", re.I)
_IDCW = re.compile(r"\b(idcw|dividend|div|income distribution|payout|reinvest\w*|bonus)\b", re.I)
_GROWTH = re.compile(r"\b(growth|gr|cumulative)\b", re.I)
# A segment that describes the plan or option rather than the scheme itself.
_PLANISH = re.compile(
    r"\b(direct|regular|retail|institutional|growth|idcw|dividend|div|income distribution|"
    r"payout|reinvest\w*|bonus|cumulative|discontinued|option|daily|weekly|fortnightly|"
    r"monthly|quarterly|half[- ]?yearly|annual|periodic)\b",
    re.I,
)
_GLUED = re.compile(r"-(direct|regular)\b.*$", re.I)  # "...Fund-Direct IDCW Payout"
_TRAILING_PLAN = re.compile(r"\s+(direct|regular)(\s+plan)?(\s+.*)?$", re.I)
_SEGREGATED = re.compile(r"\([^)]*segregated[^)]*\)", re.I)
_SPLIT = re.compile(r"\s+-\s+|\s+-(?=\S)|(?<=\S)-\s+")


@dataclass(frozen=True, slots=True)
class ParsedName:
    base: str
    plan: Plan | None
    option: Option | None


def _clean(name: str) -> str:
    n = unicodedata.normalize("NFKC", name)
    n = _DASHES.sub("-", n)
    n = _SEGREGATED.sub("", n)
    return re.sub(r"\s+", " ", n).strip()


def parse_plan_name(name: str) -> ParsedName:
    n = _clean(name)
    plan: Plan | None = "direct" if _DIRECT.search(n) else "regular" if _REGULAR.search(n) else None
    option: Option | None = "idcw" if _IDCW.search(n) else "growth" if _GROWTH.search(n) else None
    kept: list[str] = []
    for seg in (s.strip() for s in _SPLIT.split(n)):
        if kept and _PLANISH.search(seg):
            break
        kept.append(seg)
    base = _GLUED.sub("", " - ".join(kept))
    base = _TRAILING_PLAN.sub("", base).strip(" -,")
    return ParsedName(base=base or n, plan=plan, option=option)


def name_key(base: str) -> str:
    """Normalised grouping key: case, punctuation and filler words don't matter."""
    k = unicodedata.normalize("NFKC", base).lower().replace("&", " and ")
    k = re.sub(r"[^a-z0-9]+", " ", k)
    k = re.sub(r"\b(the|fund|scheme)\b", " ", k)
    return re.sub(r"\s+", " ", k).strip()


def slugify(text: str) -> str:
    s = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    s = s.replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:300]
