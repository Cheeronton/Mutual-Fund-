"""POST /analysis against the SAMPLE fixtures."""

import json
import time
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

FLEXI, LARGE, SMALL, LIQUID = 900001, 900011, 900021, 900031
MID, BAF, INDEX = 900101, 900111, 900121
HOLDINGS = Path(__file__).resolve().parents[2] / "fixtures" / "sample" / "holdings.json"


def post(client: TestClient, holdings: list[dict[str, Any]], **kw: Any) -> Any:
    r = client.post("/analysis", json={"holdings": holdings, **kw})
    assert r.status_code == 200, r.text
    return r.json()


def fixture_weights(scheme: str, as_of: str) -> dict[str, float]:
    data = json.loads(HOLDINGS.read_text(encoding="utf-8"))
    snap = next(s for s in data["snapshots"] if s["scheme"] == scheme and s["as_of"] == as_of)
    out: dict[str, float] = {}
    for h in snap["holdings"]:
        if "isin" in h:
            out[h["isin"]] = out.get(h["isin"], 0) + h["pct"]
    return out


def test_pair_matches_fixture(sample_client: TestClient) -> None:
    body = post(sample_client, [{"code": FLEXI, "value": 100000}, {"code": LARGE, "value": 50000}])
    a = fixture_weights("Sample Flexi Cap Fund", "2026-11-30")
    b = fixture_weights("Sample Large Cap Fund", "2026-11-30")
    expected = sum(min(a[k], b[k]) for k in a.keys() & b.keys())
    [pair] = body["pairs"]
    assert (pair["a"], pair["b"]) == (FLEXI, LARGE)
    assert abs(pair["overlap"] - expected) < 1e-3
    assert pair["band"] in {"low", "moderate", "high"}
    assert pair["common"][0]["contribution"] >= pair["common"][-1]["contribution"]
    assert body["kpis"]["highest_pair"] == {"a": FLEXI, "b": LARGE, "overlap": pair["overlap"]}
    assert body["total_value"] == 150000
    assert not body["assume_equal"]
    assert body["has_sample"] and not body["dates_differ"]
    flexi = body["funds"][0]
    assert flexi["as_of"] == "2026-11-30"  # latest month, not October
    assert flexi["source"] == {"name": "SAMPLE fixtures", "url": None, "is_sample": True}
    assert flexi["value"] == 100000 and abs(flexi["share"] - 66.6667) < 1e-3
    stock = body["stocks"][0]
    assert stock["value"] is not None and set(stock["funds"]) <= {FLEXI, LARGE}
    assert body["other"][0]["label"].startswith("Cash")
    assert body["bands"]["note"] == "Rule of thumb, not advice."


def test_duplicate_rows_and_shares(sample_client: TestClient) -> None:
    body = post(sample_client, [{"code": FLEXI, "value": 1000}])
    company5 = next(s for s in body["stocks"] if s["key"] == "INZ000501010")
    assert abs(company5["share"] - 2.0) < 1e-6  # 1.25 + 0.75 added together
    total = sum(s["share"] for s in body["stocks"]) + sum(o["share"] for o in body["other"])
    assert abs(total - 100) < 1e-3
    assert body["pairs"] == [] and body["kpis"]["highest_pair"] is None


def test_dates_differ_and_missing_holdings(sample_client: TestClient) -> None:
    body = post(sample_client, [{"code": FLEXI}, {"code": MID}, {"code": LIQUID}])
    assert body["dates_differ"]
    liquid = body["funds"][2]
    assert liquid["status"] == "no_holdings" and liquid["as_of"] is None
    assert len(body["pairs"]) == 1
    assert body["assume_equal"] and body["total_value"] is None
    assert body["funds"][0]["value"] is None and body["funds"][0]["share"] == 50


def test_percent_basis_has_no_rupees(sample_client: TestClient) -> None:
    body = post(
        sample_client,
        [{"code": FLEXI, "value": 60}, {"code": SMALL, "value": 40}],
        basis="percent",
    )
    assert body["total_value"] is None
    assert all(s["value"] is None for s in body["stocks"])
    assert abs(body["funds"][0]["share"] - 60) < 1e-6


def test_options_change_matching(sample_client: TestClient) -> None:
    pair = [{"code": BAF}, {"code": INDEX}]
    plain = post(sample_client, pair)["pairs"][0]["overlap"]
    through = post(sample_client, pair, options={"look_through": True})
    assert through["pairs"][0]["overlap"] > plain
    assert through["funds"][0]["unresolved_units"] == []
    equity = post(sample_client, pair, options={"equity_only": True})["pairs"][0]["overlap"]
    assert equity > plain  # BAF's 62% equity is rescaled to 100%

    flexi_index = [{"code": FLEXI}, {"code": INDEX}]
    by_isin = post(sample_client, flexi_index)["pairs"][0]
    by_issuer = post(sample_client, flexi_index, options={"issuer_level": True})["pairs"][0]
    # The partly-paid Company 003 line only matches at issuer level.
    assert by_issuer["a_in_b"] > by_isin["a_in_b"]
    assert any(c["key"] == "issuer:INZ0003" for c in by_issuer["common"])


def test_rejects_bad_input(sample_client: TestClient) -> None:
    def status(payload: dict[str, Any]) -> int:
        code: int = sample_client.post("/analysis", json=payload).status_code
        return code

    assert status({"holdings": []}) == 422
    assert status({"holdings": [{"code": FLEXI}] * 2}) == 422
    assert status({"holdings": [{"code": 900000 + i} for i in range(11)]}) == 422
    assert status({"holdings": [{"code": FLEXI, "value": -5}]}) == 422
    assert status({"holdings": [{"code": FLEXI, "pan": "X"}]}) == 422
    assert status({"holdings": [{"code": 12}]}) == 422
    assert status({"holdings": [{"code": FLEXI, "value": 120}], "basis": "percent"}) == 422
    assert status({"holdings": [{"code": FLEXI}, {"code": 900002}]}) == 422  # same scheme
    r = sample_client.post("/analysis", json={"holdings": [{"code": 999999}]})
    assert r.status_code == 404 and "999999" in r.json()["detail"]


def test_ten_funds_are_fast(sample_client: TestClient) -> None:
    codes = [FLEXI, LARGE, SMALL, LIQUID, MID, BAF, INDEX]
    payload = {
        "holdings": [{"code": c, "value": 10000} for c in codes],
        "options": {"look_through": True},
    }
    sample_client.post("/analysis", json=payload)  # warm the cache
    start = time.perf_counter()
    r = sample_client.post("/analysis", json=payload)
    assert r.status_code == 200
    assert time.perf_counter() - start < 0.3
