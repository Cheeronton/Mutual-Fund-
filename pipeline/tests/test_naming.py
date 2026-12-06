import pytest
from overlap_api.db.models import AssetClass

from overlap_pipeline.schemes.categories import classify, split_category
from overlap_pipeline.schemes.naming import name_key, parse_plan_name, slugify


@pytest.mark.parametrize(
    ("raw", "base", "plan", "option"),
    [
        (
            "Sample Flexi Cap Fund - Direct Plan - Growth",
            "Sample Flexi Cap Fund",
            "direct",
            "growth",
        ),
        (
            "Sample Flexi Cap Fund - Regular Plan - IDCW",
            "Sample Flexi Cap Fund",
            "regular",
            "idcw",
        ),
        (
            "Sample Flexi Cap Fund - Direct Plan - Growth Option",
            "Sample Flexi Cap Fund",
            "direct",
            "growth",
        ),
        (
            "Sample Value Fund - Regular Plan - Income Distribution cum capital withdrawal",
            "Sample Value Fund",
            "regular",
            "idcw",
        ),
        ("Sample Debt Fund-Direct IDCW Payout", "Sample Debt Fund", "direct", "idcw"),
        (
            "Sample Fixed Maturity Plan (FMP) - Series 7 (1100 Days) - Direct Plan - Growth",
            "Sample Fixed Maturity Plan (FMP) - Series 7 (1100 Days)",
            "direct",
            "growth",
        ),
        (
            "Sample Short Term Fund (the scheme has 2 segregated portfolios) - Regular Plan - Growth Option",
            "Sample Short Term Fund",
            "regular",
            "growth",
        ),
        ("Sample Nifty 50 ETF", "Sample Nifty 50 ETF", None, None),
        (
            "SAMPLE GILT FUND - Regular Plan - Growth",
            "SAMPLE GILT FUND",
            "regular",
            "growth",
        ),
        (
            "Sample Liquid Fund \N{EN DASH} Direct Plan \N{EN DASH} Daily IDCW",
            "Sample Liquid Fund",
            "direct",
            "idcw",
        ),
        (
            "Sample Index Fund Direct Plan Growth",
            "Sample Index Fund",
            "direct",
            "growth",
        ),
        (
            "Sample - Gilt Fund - Regular Plan - Growth",
            "Sample - Gilt Fund",
            "regular",
            "growth",
        ),
    ],
)
def test_parse_plan_name(raw: str, base: str, plan: str | None, option: str | None) -> None:
    p = parse_plan_name(raw)
    assert (p.base, p.plan, p.option) == (base, plan, option)


def test_all_plans_of_a_scheme_share_one_key() -> None:
    names = [
        "Sample Large & Mid Cap Fund - Direct Plan - Growth",
        "Sample Large and Mid Cap Fund - Regular Plan - IDCW",
        "SAMPLE LARGE & MID CAP FUND - Direct Plan - IDCW Reinvestment",
    ]
    assert len({name_key(parse_plan_name(n).base) for n in names}) == 1


def test_different_series_stay_apart() -> None:
    a = parse_plan_name("Sample FMP - Series 1 - Direct Plan - Growth").base
    b = parse_plan_name("Sample FMP - Series 2 - Direct Plan - Growth").base
    assert name_key(a) != name_key(b)


def test_slugify() -> None:
    assert slugify("Sample Large & Mid Cap Fund") == "sample-large-and-mid-cap-fund"
    assert slugify("  Sample — Fund (FMP) ") == "sample-fund-fmp"


@pytest.mark.parametrize(
    ("raw", "name", "asset_class", "equity_oriented"),
    [
        (
            "Equity Scheme - Flexi Cap Fund",
            "Sample Flexi Cap Fund",
            AssetClass.EQUITY,
            True,
        ),
        (
            "Equity Schemes - Sectoral Fund",
            "Sample Banking Fund",
            AssetClass.EQUITY,
            True,
        ),
        (
            "Hybrid Scheme - Aggressive Hybrid Fund",
            "Sample Hybrid",
            AssetClass.HYBRID,
            True,
        ),
        (
            "Hybrid Schemes - Arbitrage Fund",
            "Sample Arbitrage",
            AssetClass.HYBRID,
            True,
        ),
        (
            "Hybrid Scheme - Conservative Hybrid Fund",
            "Sample CHF",
            AssetClass.HYBRID,
            False,
        ),
        ("Debt Scheme - Liquid Fund", "Sample Liquid", AssetClass.DEBT, False),
        (
            "Income/Debt Oriented Schemes - Gilt Fund",
            "Sample Gilt",
            AssetClass.DEBT,
            False,
        ),
        (
            "Index Funds - Equity Funds",
            "Sample Nifty 50 Index Fund",
            AssetClass.INDEX_EQUITY,
            True,
        ),
        (
            "Other Scheme - Index Funds",
            "Sample Nifty 50 Index Fund",
            AssetClass.INDEX_EQUITY,
            True,
        ),
        (
            "Other Scheme - Index Funds",
            "Sample CRISIL-IBX SDL Index Fund",
            AssetClass.OTHER,
            False,
        ),
        (
            "Exchange Traded Funds (ETFs) - Equity ETF",
            "Sample Nifty ETF",
            AssetClass.ETF_EQUITY,
            True,
        ),
        ("Other Scheme - Gold ETF", "Sample Gold ETF", AssetClass.OTHER, False),
        (
            "Exchange Traded Funds (ETFs) - Debt ETF",
            "Sample G-Sec ETF",
            AssetClass.OTHER,
            False,
        ),
        (
            "Solution Oriented Scheme - Retirement Fund",
            "Sample Retirement",
            AssetClass.SOLUTION,
            False,
        ),
        ("Other Scheme - FoF Overseas", "Sample FoF", AssetClass.FOF, False),
        (None, "Sample Unknown", AssetClass.OTHER, False),
    ],
)
def test_classify(
    raw: str | None, name: str, asset_class: AssetClass, equity_oriented: bool
) -> None:
    info = classify(raw, name)
    assert info.asset_class is asset_class
    assert info.is_equity_oriented is equity_oriented


def test_split_category_keeps_source_text() -> None:
    assert split_category("Equity Scheme - Large & Mid Cap Fund") == (
        "Equity Scheme",
        "Large & Mid Cap Fund",
    )
    assert split_category("Gilt") == ("Gilt", None)
