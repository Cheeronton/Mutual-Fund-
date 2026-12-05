"""Common interface for AMC monthly portfolio disclosure parsers (brief §4.2).

parse(file) -> list[SchemePortfolio(scheme_name_raw, as_of_date, holdings[])]
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path

from overlap_pipeline.instruments import InstrumentType


@dataclass(frozen=True, slots=True)
class Holding:
    name: str
    isin: str | None  # cash, TREPS and some derivatives have none
    industry: str | None  # the AMC's own label; mapped to one taxonomy later
    instrument_type: InstrumentType
    quantity: Decimal | None
    market_value_lakh: Decimal | None  # AMC files report ₹ lakh; convert explicitly downstream
    pct_net_assets: Decimal
    rating: str | None = None  # debt only


@dataclass(frozen=True, slots=True)
class SchemePortfolio:
    scheme_name_raw: str  # exactly as written in the file; mapped to a parent scheme later
    as_of_date: date
    holdings: tuple[Holding, ...] = field(default_factory=tuple)
    sheet_name: str | None = None


class AmcAdapter(ABC):
    """Parses one AMC's disclosure file. Subclasses must not guess: unknown rows raise or are reported."""

    #: Stable short id, e.g. used for /fixtures/amc/<slug>/.
    slug: str
    #: Human name of the AMC, for reports.
    amc_name: str

    @abstractmethod
    def parse(self, file: Path) -> list[SchemePortfolio]:
        """Read one monthly disclosure file and return every scheme portfolio in it."""
