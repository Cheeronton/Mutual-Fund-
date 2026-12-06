"""Generate fixtures/sample/holdings.json: SAMPLE portfolios for development and tests.

Every company, ISIN, weight and AUM here is invented. Companies are "Company 001" to
"Company 060"; their ISINs start with "INZ", which no real Indian issuer uses, and
the one fund-unit ISIN starts with "INFZZZ". The output is deterministic:

    python fixtures/sample/make_holdings.py
"""

import json
import random
from pathlib import Path

OUT = Path(__file__).with_name("holdings.json")

INDUSTRIES = [
    "Banks",
    "IT - Software",
    "Pharmaceuticals",
    "Automobiles",
    "FMCG",
    "Finance",
    "Power",
    "Capital Goods",
    "Cement",
    "Retailing",
]


def company(n: int) -> dict[str, object]:
    bucket = "Large Cap" if n <= 20 else "Mid Cap" if n <= 40 else "Small Cap"
    return {
        "isin": f"INZ{n:04d}01010",
        "name": f"Company {n:03d}",
        "issuer_key": f"INZ{n:04d}",
        "instrument_type": "domestic_equity",
        "industry": INDUSTRIES[(n - 1) % len(INDUSTRIES)],
        "mcap_bucket": bucket,
    }


SECURITIES = [company(n) for n in range(1, 61)] + [
    {
        "isin": "INZ000301029",
        "name": "Company 003 (partly paid)",
        "issuer_key": "INZ0003",
        "instrument_type": "domestic_equity",
        "industry": INDUSTRIES[2],
        "mcap_bucket": "Large Cap",
    },
    {
        "isin": "INZ0901D7015",
        "name": "Sample Finance Ltd 7.50% NCD",
        "issuer_key": None,
        "instrument_type": "corporate_debt",
        "industry": None,
        "mcap_bucket": None,
    },
    {
        "isin": "INZ0902G6024",
        "name": "Sample Government Bond 2034",
        "issuer_key": None,
        "instrument_type": "govt_securities",
        "industry": None,
        "mcap_bucket": None,
    },
    {
        "isin": "INFZZZ900121",
        "name": "Demo Sample 50 Index Fund - Direct Growth (units)",
        "issuer_key": None,
        "instrument_type": "mf_units",
        "industry": None,
        "mcap_bucket": None,
    },
]


def spread(rng: random.Random, companies: list[int], total: float) -> list[tuple[str, float]]:
    """Random weights over the given companies that add up to `total`, largest first."""
    raw = sorted((rng.uniform(0.4, 1.0) ** 2 for _ in companies), reverse=True)
    scale = total / sum(raw)
    weights = [round(r * scale, 2) for r in raw]
    weights[-1] = round(total - sum(weights[:-1]), 2)
    return [(f"INZ{n:04d}01010", w) for n, w in zip(companies, weights, strict=True)]


def cash(w: float) -> dict[str, object]:
    return {"name": "TREPS and net current assets", "instrument_type": "cash_equivalents", "pct": w}


def rows(pairs: list[tuple[str, float]]) -> list[dict[str, object]]:
    return [{"isin": i, "pct": w} for i, w in pairs]


def build() -> dict[str, object]:
    rng = random.Random(2026)
    index_companies = list(range(1, 21))
    index_w = [round((21 - n) / 210 * 99.5, 2) for n in index_companies]
    index_w[-1] = round(99.5 - sum(index_w[:-1]), 2)

    flexi = spread(rng, [1, 2, 4, 6, 7, 8, 9, 10, 11, 12, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 41, 42, 43, 44, 45], 93.5)
    # Company 005 disclosed in two rows (e.g. two lots) and Company 003 also held partly paid.
    flexi_rows = rows(flexi) + [
        {"isin": "INZ000501010", "pct": 1.25},
        {"isin": "INZ000501010", "pct": 0.75},
        {"isin": "INZ000301010", "pct": 1.5},
        {"isin": "INZ000301029", "pct": 0.5},
        cash(2.5),
    ]
    flexi_oct = rows(spread(random.Random(10), [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 21, 22, 23, 24, 25, 26, 27, 28, 41, 42], 97.0)) + [cash(3.0)]

    snapshots = [
        {
            "scheme": "Sample Flexi Cap Fund",
            "as_of": "2026-11-30",
            "aum_cr": 12500,
            "holdings": flexi_rows,
        },
        {
            "scheme": "Sample Flexi Cap Fund",
            "as_of": "2026-10-31",
            "aum_cr": 12100,
            "holdings": flexi_oct,
        },
        {
            "scheme": "Sample Large Cap Fund",
            "as_of": "2026-11-30",
            "aum_cr": 30400,
            "holdings": rows(spread(rng, list(range(1, 26)), 98.0)) + [cash(2.0)],
        },
        {
            "scheme": "Sample Small Cap Fund",
            "as_of": "2026-11-30",
            "aum_cr": 8200,
            "holdings": rows(spread(rng, list(range(35, 61)), 95.0)) + [cash(5.0)],
        },
        {
            "scheme": "Demo Mid Cap Fund",
            "as_of": "2026-10-31",
            "aum_cr": 15800,
            "holdings": rows(spread(rng, [*range(14, 21), *range(21, 46)], 97.0)) + [cash(3.0)],
        },
        {
            "scheme": "Demo Balanced Advantage Fund",
            "as_of": "2026-10-31",
            "aum_cr": 22000,
            "holdings": rows(spread(rng, list(range(1, 16)), 62.0))
            + [
                {"isin": "INZ0901D7015", "pct": 18.0},
                {"isin": "INZ0902G6024", "pct": 10.0},
                {"isin": "INFZZZ900121", "pct": 6.0},
                {"name": "Index futures (hedge)", "instrument_type": "derivatives", "pct": 1.5},
                cash(2.5),
            ],
        },
        {
            "scheme": "Demo Sample 50 Index Fund",
            "as_of": "2026-10-31",
            "aum_cr": 4300,
            "holdings": rows([(f"INZ{n:04d}01010", w) for n, w in zip(index_companies, index_w, strict=True)])
            + [cash(0.5)],
        },
    ]
    return {
        "_note": "SAMPLE data: invented portfolios for development and tests. Not real companies, weights or AUM.",
        "source": "SAMPLE fixtures",
        "securities": SECURITIES,
        "snapshots": snapshots,
    }


if __name__ == "__main__":
    OUT.write_text(json.dumps(build(), indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {OUT}")
