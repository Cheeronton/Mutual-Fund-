"""Overlap engine (brief §6). Pure functions over in-memory fund portfolios.

Notation: w(f, s) is the weight of security s in fund f, as % of net assets;
V(f) is the ₹ the user holds in fund f.
"""

from overlap_api.engine.core import (
    Analysis,
    Band,
    Bands,
    CommonRow,
    FundInput,
    FundView,
    Options,
    PairResult,
    Position,
    Resolver,
    SecurityInfo,
    StockExposure,
    analyse,
    band_for,
    normalise,
    pairwise,
)

__all__ = [
    "Analysis",
    "Band",
    "Bands",
    "CommonRow",
    "FundInput",
    "FundView",
    "Options",
    "PairResult",
    "Position",
    "Resolver",
    "SecurityInfo",
    "StockExposure",
    "analyse",
    "band_for",
    "normalise",
    "pairwise",
]
