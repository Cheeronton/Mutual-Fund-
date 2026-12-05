"""Instrument types every AMC adapter maps its rows onto (brief §4.2)."""

import re
from enum import StrEnum

ISIN_RE = re.compile(r"^IN[A-Z0-9]{10}$")


class InstrumentType(StrEnum):
    DOMESTIC_EQUITY = "domestic_equity"
    FOREIGN_EQUITY = "foreign_equity"
    ADR_GDR = "adr_gdr"
    PREFERENCE_SHARES = "preference_shares"
    REIT_INVIT = "reit_invit"
    MF_UNITS = "mf_units"  # MF units and ETFs; ISIN starts with INF
    CORPORATE_DEBT = "corporate_debt"  # incl. money market
    GOVT_SECURITIES = "govt_securities"  # G-secs, SDLs, T-bills
    DERIVATIVES = "derivatives"
    COMMODITIES = "commodities"  # gold, silver
    CASH_EQUIVALENTS = "cash_equivalents"  # cash, TREPS, net current assets


# Excluded from overlap matching by default and shown as separate rows (brief §6.8).
NON_MATCHING = frozenset(
    {InstrumentType.DERIVATIVES, InstrumentType.CASH_EQUIVALENTS},
)

EQUITY_LIKE = frozenset(
    {
        InstrumentType.DOMESTIC_EQUITY,
        InstrumentType.FOREIGN_EQUITY,
        InstrumentType.ADR_GDR,
        InstrumentType.PREFERENCE_SHARES,
    }
)


def is_valid_indian_isin(isin: str) -> bool:
    return bool(ISIN_RE.match(isin))


def is_mf_unit_isin(isin: str) -> bool:
    """Mutual fund units and ETFs carry INF ISINs."""
    return isin.startswith("INF") and is_valid_indian_isin(isin)
