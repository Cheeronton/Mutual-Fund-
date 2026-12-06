from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
import yaml

from overlap_pipeline.__main__ import main
from overlap_pipeline.adapters import AmcAdapter, Holding, SchemePortfolio
from overlap_pipeline.instruments import (
    NON_MATCHING,
    InstrumentType,
    is_mf_unit_isin,
    is_valid_indian_isin,
)

MAPPINGS = Path(__file__).parent.parent / "mappings"


def test_isin_rules() -> None:
    assert is_valid_indian_isin("INE000A01010")
    assert not is_valid_indian_isin("INE000A0101")  # too short
    assert not is_valid_indian_isin("US0378331005")
    assert is_mf_unit_isin("INF000A01AB1")
    assert not is_mf_unit_isin("INE000A01010")


def test_cash_and_derivatives_do_not_match() -> None:
    assert InstrumentType.CASH_EQUIVALENTS in NON_MATCHING
    assert InstrumentType.DOMESTIC_EQUITY not in NON_MATCHING


def test_adapter_contract() -> None:
    class FakeAdapter(AmcAdapter):
        slug = "sample-amc"
        amc_name = "Sample AMC"

        def parse(self, file: Path) -> list[SchemePortfolio]:
            h = Holding(
                name="Company 001",
                isin="INE000A01010",
                industry="Banks",
                instrument_type=InstrumentType.DOMESTIC_EQUITY,
                quantity=Decimal(100),
                market_value_lakh=Decimal("12.5"),
                pct_net_assets=Decimal("8.0"),
            )
            return [SchemePortfolio("Sample Fund A", date(2026, 10, 31), (h,))]

    out = FakeAdapter().parse(Path("unused.xlsx"))
    assert out[0].holdings[0].pct_net_assets == Decimal("8.0")
    with pytest.raises(TypeError):
        AmcAdapter()  # type: ignore[abstract]


def test_overrides_file_is_valid_yaml() -> None:
    data = yaml.safe_load((MAPPINGS / "scheme_overrides.yaml").read_text(encoding="utf-8"))
    assert data == {"overrides": []}
    plans = yaml.safe_load((MAPPINGS / "plan_overrides.yaml").read_text(encoding="utf-8"))
    assert plans == {"overrides": []}


def test_cli_reports_unimplemented_jobs() -> None:
    assert main(["holdings"]) == 2
    with pytest.raises(SystemExit):
        main(["unknown"])
