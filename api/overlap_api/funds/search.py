"""In-memory fund search: fast prefix matching over a few thousand parent schemes."""

import re
import unicodedata
from dataclasses import dataclass, field

_WORD = re.compile(r"[a-z0-9]+")
_FILLER = frozenset({"fund", "the", "scheme", "plan", "mutual", "mf", "of", "and"})


def tokens(text: str) -> list[str]:
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return _WORD.findall(t.replace("&", " and "))


@dataclass(frozen=True, slots=True)
class PlanEntry:
    code: int
    plan: str | None
    option: str | None
    is_active: bool


@dataclass(frozen=True, slots=True)
class SchemeEntry:
    id: int
    slug: str
    name: str
    amc: str
    category: str | None
    sub_category: str | None
    asset_class: str
    is_equity_oriented: bool
    plans: tuple[PlanEntry, ...]
    name_words: tuple[str, ...] = field(default=())
    amc_words: tuple[str, ...] = field(default=())

    @property
    def default_plan(self) -> PlanEntry | None:
        """Direct-Growth first, then Regular-Growth, then any active plan."""
        active = [p for p in self.plans if p.is_active] or list(self.plans)
        order = {("direct", "growth"): 0, ("regular", "growth"): 1, ("direct", "idcw"): 2}
        return min(active, key=lambda p: (order.get((p.plan or "", p.option or ""), 3), p.code))


def make_entry(**kw: object) -> SchemeEntry:
    name = str(kw["name"])
    amc = str(kw["amc"])
    return SchemeEntry(
        **kw,  # type: ignore[arg-type]
        name_words=tuple(tokens(name)),
        amc_words=tuple(w for w in tokens(amc) if w not in _FILLER),
    )


@dataclass
class SearchIndex:
    entries: list[SchemeEntry]
    _by_code: dict[int, SchemeEntry] = field(default_factory=dict, init=False)

    def __post_init__(self) -> None:
        self._by_code = {p.code: e for e in self.entries for p in e.plans}

    def search(
        self, query: str, *, asset_classes: frozenset[str] | None = None, limit: int = 10
    ) -> list[SchemeEntry]:
        q = tokens(query)
        if not q:
            return []
        if len(q) == 1 and q[0].isdigit() and int(q[0]) in self._by_code:
            return [self._by_code[int(q[0])]]
        content = [t for t in q if t not in _FILLER]
        if not content:
            return []

        scored: list[tuple[float, SchemeEntry]] = []
        for e in self.entries:
            if asset_classes is not None and e.asset_class not in asset_classes:
                continue
            score = 0.0
            for t in content:
                in_name = [w for w in e.name_words if w.startswith(t)]
                in_amc = [w for w in e.amc_words if w.startswith(t)]
                if not in_name and not in_amc:
                    break
                score += 3 if in_name else 1
                if t in e.name_words or t in e.amc_words:
                    score += 1  # whole-word match beats a prefix
            else:
                if e.name_words and e.name_words[0].startswith(content[0]):
                    score += 2
                score -= len(e.name_words) * 0.05  # prefer tighter names
                if e.is_equity_oriented:
                    score += 0.5
                scored.append((score, e))
        scored.sort(key=lambda se: (-se[0], se[1].name))
        return [e for _, e in scored[:limit]]

    def by_slug(self, slug: str) -> SchemeEntry | None:
        for e in self.entries:
            if e.slug == slug:
                return e
        return None
