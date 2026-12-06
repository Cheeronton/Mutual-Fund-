"""Overlap engine tests, starting with the worked example from the brief (§6)."""

import pytest

from overlap_api.engine import (
    Band,
    Bands,
    FundInput,
    Options,
    Position,
    analyse,
    band_for,
    normalise,
    pairwise,
)
from overlap_api.instruments import InstrumentType as T

EQ = T.DOMESTIC_EQUITY


def pos(isin: str, w: float, t: T = EQ, **kw: str) -> Position:
    return Position(
        name=kw.pop("name", f"Company {isin[-3:]}"), isin=isin, instrument_type=t, weight=w, **kw
    )


def fund(fid: str, *ps: Position, arbitrage: bool = False) -> FundInput:
    return FundInput(id=fid, name=f"Sample Fund {fid}", positions=ps, is_arbitrage=arbitrage)


# X, Y, Z, W from the brief. The rest of each fund sits in stocks the other fund lacks.
X, Y, Z, W = "INZ000000X01", "INZ000000Y01", "INZ000000Z01", "INZ000000W01"
FUND_A = fund("A", pos(X, 8), pos(Y, 6), pos(Z, 5), pos("INZ0000A0001", 81))
FUND_B = fund("B", pos(X, 5), pos(Y, 8), pos(W, 4), pos("INZ0000B0001", 83))


class TestWorkedExample:
    def test_pairwise(self) -> None:
        r = pairwise(normalise(FUND_A), normalise(FUND_B))
        assert r.overlap == pytest.approx(11)  # min(8,5) + min(6,8)
        assert r.a_in_b == pytest.approx(14)  # 8 + 6
        assert r.b_in_a == pytest.approx(13)  # 5 + 8
        assert r.common_count == 2
        # The brief counts only X, Y, Z, W: |{X,Y}| / |{X,Y,Z,W}|.
        a = normalise(fund("A", pos(X, 8), pos(Y, 6), pos(Z, 5)))
        b = normalise(fund("B", pos(X, 5), pos(Y, 8), pos(W, 4)))
        assert pairwise(a, b).jaccard == pytest.approx(0.5)

    def test_exposure(self) -> None:
        r = analyse([FUND_A, FUND_B], [100_000, 50_000])
        e = {s.key: s for s in r.stocks}
        assert e[X].value == pytest.approx(10_500)
        assert e[Y].value == pytest.approx(10_000)
        assert e[Z].value == pytest.approx(5_000)
        assert e[W].value == pytest.approx(2_000)
        assert round(e[X].share, 2) == 7.00
        assert round(e[Y].share, 2) == 6.67
        assert round(e[Z].share, 2) == 3.33
        assert round(e[W].share, 2) == 1.33
        assert round(r.shared_exposure, 2) == 13.67
        assert r.total == 150_000
        assert not r.assume_equal

    def test_common_rows_sorted_by_contribution(self) -> None:
        r = pairwise(normalise(FUND_A), normalise(FUND_B))
        assert [(c.key, c.contribution) for c in r.common] == [(Y, 6), (X, 5)]
        assert r.only_a[0] == "INZ0000A0001"
        assert set(r.only_b) == {W, "INZ0000B0001"}


class TestEdgeCases:
    def test_identical_funds(self) -> None:
        a = fund("A", pos(X, 60), pos(Y, 40))
        b = fund("B", pos(X, 60), pos(Y, 40))
        r = pairwise(normalise(a), normalise(b))
        assert r.overlap == pytest.approx(100)
        assert r.jaccard == 1

    def test_disjoint_funds(self) -> None:
        r = pairwise(normalise(fund("A", pos(X, 100))), normalise(fund("B", pos(Y, 100))))
        assert r.overlap == 0
        assert r.common_count == 0
        assert r.jaccard == 0

    def test_single_fund_has_no_pairs(self) -> None:
        r = analyse([FUND_A], [10_000])
        assert r.pairs == ()
        assert r.highest_pair is None
        assert r.shared_exposure == 0

    def test_weights_not_summing_to_100(self) -> None:
        a = fund("A", pos(X, 30), pos(Y, 20))  # adds up to 50%
        v = normalise(a)
        assert v.warnings and "50.0%" in v.warnings[0]
        # Raw weights are used as disclosed; nothing is silently rescaled.
        assert pairwise(v, normalise(fund("B", pos(X, 40), pos(Z, 60)))).overlap == pytest.approx(
            30
        )
        assert not normalise(FUND_A).warnings
        within = fund("C", pos(X, 50), pos(Y, 48))  # 98%, inside the ±3 tolerance
        assert not normalise(within).warnings

    def test_duplicate_isin_rows_are_added(self) -> None:
        a = fund("A", pos(X, 3), pos(X, 2), pos(Y, 95))
        v = normalise(a)
        assert v.weights[X] == pytest.approx(5)
        assert pairwise(v, normalise(fund("B", pos(X, 10), pos(Z, 90)))).overlap == pytest.approx(5)

    def test_rows_without_isin_never_match_other_funds(self) -> None:
        nameless = Position(name="Unlisted Co", isin=None, instrument_type=EQ, weight=10)
        a = fund("A", nameless, pos(X, 90))
        b = fund("B", nameless, pos(X, 90))
        assert pairwise(normalise(a), normalise(b)).overlap == pytest.approx(90)

    def test_duplicate_fund_rejected(self) -> None:
        with pytest.raises(ValueError):
            analyse([FUND_A, FUND_A])

    def test_negative_amount_rejected(self) -> None:
        with pytest.raises(ValueError):
            analyse([FUND_A, FUND_B], [100, -1])


class TestAmounts:
    def test_missing_amounts_assume_equal(self) -> None:
        r = analyse([FUND_A, FUND_B])
        assert r.assume_equal
        assert r.values == (1.0, 1.0)
        e = {s.key: s for s in r.stocks}
        assert e[X].share == pytest.approx((8 + 5) / 2)

    def test_partly_missing_amounts_also_assume_equal(self) -> None:
        assert analyse([FUND_A, FUND_B], [100, None]).assume_equal
        assert analyse([FUND_A, FUND_B], [0, 0]).assume_equal

    def test_amount_count_must_match(self) -> None:
        with pytest.raises(ValueError):
            analyse([FUND_A, FUND_B], [100])


class TestConcentration:
    def test_top10_hhi_effective(self) -> None:
        # Two equal funds of 4 stocks at 25% each, no overlap: 8 stocks at 12.5%.
        a = fund("A", *(pos(f"INZ00000A{i:03d}", 25) for i in range(4)))
        b = fund("B", *(pos(f"INZ00000B{i:03d}", 25) for i in range(4)))
        r = analyse([a, b], [1, 1])
        assert r.unique_stocks == 8
        assert r.top10_share == pytest.approx(100)
        assert r.hhi == pytest.approx(8 * 0.125**2)
        assert r.effective_stocks == pytest.approx(8)

    def test_top10_counts_only_ten(self) -> None:
        a = fund("A", *(pos(f"INZ00000A{i:03d}", 5) for i in range(20)))
        assert analyse([a], [1]).top10_share == pytest.approx(50)


class TestOptions:
    def test_cash_and_derivatives_kept_apart(self) -> None:
        a = fund(
            "A",
            pos(X, 70),
            Position("TREPS", None, T.CASH_EQUIVALENTS, 20),
            Position("Index futures", None, T.DERIVATIVES, 10),
            arbitrage=True,
        )
        b = fund("B", pos(X, 50), Position("TREPS", None, T.CASH_EQUIVALENTS, 50))
        va, vb = normalise(a), normalise(b)
        assert pairwise(va, vb).overlap == pytest.approx(50)  # TREPS never matches
        assert va.other == {"Cash, TREPS and net current assets": 20, "Derivatives": 10}
        r = analyse([a, b], [100, 100])
        assert r.other["Cash, TREPS and net current assets"] == pytest.approx(35)
        assert r.funds[0].is_arbitrage

    def test_equity_only_rescales(self) -> None:
        a = fund(
            "A",
            pos(X, 30),
            pos(Y, 30),
            pos("INZ0000D0001", 40, T.CORPORATE_DEBT),
        )
        v = normalise(a, Options(equity_only=True))
        assert v.weights == {X: pytest.approx(50), Y: pytest.approx(50)}
        assert v.other == {}

    def test_equity_only_with_no_equity(self) -> None:
        a = fund("A", pos("INZ0000D0001", 100, T.CORPORATE_DEBT))
        v = normalise(a, Options(equity_only=True))
        assert v.weights == {}
        assert v.warnings

    def test_issuer_level_groups_partly_paid_shares(self) -> None:
        full = pos("INZ000501001", 6, issuer_key="INZ0005")
        partly = pos("INZ000501029", 2, issuer_key="INZ0005", name="Company 005 (partly paid)")
        a = fund("A", full, partly, pos(X, 92))
        b = fund("B", pos("INZ000501001", 5, issuer_key="INZ0005"), pos(Y, 95))
        assert pairwise(normalise(a), normalise(b)).overlap == pytest.approx(5)
        opts = Options(issuer_level=True)
        va, vb = normalise(a, opts), normalise(b, opts)
        assert va.weights["issuer:INZ0005"] == pytest.approx(8)
        assert va.info["issuer:INZ0005"].isin is None
        assert pairwise(va, vb).overlap == pytest.approx(5)
        assert pairwise(va, vb).a_in_b == pytest.approx(8)

    def test_look_through_expands_fund_units(self) -> None:
        index = fund("IDX", pos(X, 50), pos(Y, 50))
        units = pos("INFZZZ000001", 40, T.MF_UNITS, name="Sample Index Fund units")
        a = fund("A", units, pos(Z, 60))
        b = fund("B", pos(X, 30), pos(W, 70))
        resolver = {"INFZZZ000001": index}.get
        assert pairwise(normalise(a), normalise(b)).overlap == 0
        va = normalise(a, Options(look_through=True), resolver)
        assert va.weights == {X: pytest.approx(20), Y: pytest.approx(20), Z: pytest.approx(60)}
        assert pairwise(va, normalise(b)).overlap == pytest.approx(20)

    def test_look_through_stops_at_depth_two(self) -> None:
        level3 = fund("L3", pos(X, 100))
        level2 = fund("L2", pos("INFZZZ000003", 100, T.MF_UNITS))
        level1 = fund("L1", pos("INFZZZ000002", 100, T.MF_UNITS))
        top = fund("TOP", pos("INFZZZ000001", 100, T.MF_UNITS))
        resolver = {"INFZZZ000001": level1, "INFZZZ000002": level2, "INFZZZ000003": level3}.get
        v = normalise(top, Options(look_through=True), resolver)
        # Two levels expanded (L1, L2); L2's units in L3 stay as units.
        assert v.weights == {"INFZZZ000003": pytest.approx(100)}

    def test_look_through_survives_cycles_and_misses(self) -> None:
        loop = fund("LOOP", pos("INFZZZ000009", 50, T.MF_UNITS), pos(X, 50))
        resolver = {"INFZZZ000009": loop}.get
        v = normalise(loop, Options(look_through=True), resolver)
        assert sum(v.weights.values()) == pytest.approx(100)
        missing = fund("M", pos("INFZZZ000404", 100, T.MF_UNITS, name="Unknown units"))
        vm = normalise(missing, Options(look_through=True), lambda _: None)
        assert vm.weights == {"INFZZZ000404": 100}
        assert vm.unresolved_units == ["Unknown units"]


class TestSplits:
    def test_sector_and_mcap(self) -> None:
        a = fund(
            "A",
            pos(X, 60, industry="Banks", mcap_bucket="Large Cap"),
            pos(Y, 40, industry="IT - Software", mcap_bucket="Small Cap"),
        )
        b = fund("B", pos(X, 100, industry="Banks", mcap_bucket="Large Cap"))
        r = analyse([a, b], [100, 100])
        assert r.sectors == {"Banks": pytest.approx(80), "IT - Software": pytest.approx(20)}
        assert r.mcap == {"Large Cap": pytest.approx(80), "Small Cap": pytest.approx(20)}
        assert r.fund_sectors["A"] == {"Banks": 60, "IT - Software": 40}
        assert list(r.sectors) == ["Banks", "IT - Software"]


def test_bands() -> None:
    assert band_for(19.9) is Band.LOW
    assert band_for(20) is Band.MODERATE
    assert band_for(40) is Band.MODERATE
    assert band_for(40.1) is Band.HIGH
    assert band_for(25, Bands(low_below=30, high_above=50)) is Band.LOW
