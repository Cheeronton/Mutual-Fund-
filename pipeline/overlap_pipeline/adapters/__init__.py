"""One adapter per AMC, all behind the AmcAdapter interface. Real adapters arrive in M3."""

from overlap_pipeline.adapters.base import AmcAdapter, Holding, SchemePortfolio

__all__ = ["AmcAdapter", "Holding", "SchemePortfolio"]
