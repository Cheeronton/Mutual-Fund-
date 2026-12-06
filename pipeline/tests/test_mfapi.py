from datetime import date
from decimal import Decimal

import httpx
import pytest

from overlap_pipeline.http import PoliteClient, SourceUnavailable
from overlap_pipeline.sources.mfapi import (
    MfapiClient,
    SourceDataError,
    parse_latest,
    parse_list,
)

UA = "OverlapTracker/test"


def latest_payload(code: int = 900001, nav: str = "12.34500") -> dict[str, object]:
    return {
        "meta": {
            "fund_house": "Sample Mutual Fund",
            "scheme_type": "Open Ended Schemes",
            "scheme_category": "Equity Scheme - Flexi Cap Fund",
            "scheme_code": code,
            "scheme_name": "Sample Flexi Cap Fund - Direct Plan - Growth",
            "isin_growth": "INF000S01AA1",
            "isin_div_reinvestment": None,
        },
        "data": [{"date": "04-12-2026", "nav": nav}],
        "status": "SUCCESS",
    }


def test_parse_list() -> None:
    rows = parse_list(
        [
            {
                "schemeCode": 1,
                "schemeName": " A ",
                "isinGrowth": "INF000S01AA1",
                "isinDivReinvestment": "-",
            }
        ]
    )
    assert rows[0].name == "A"
    assert rows[0].isin_growth == "INF000S01AA1"
    assert rows[0].isin_idcw is None
    with pytest.raises(SourceDataError):
        parse_list({"not": "a list"})
    with pytest.raises(SourceDataError):
        parse_list([{"schemeName": "no code"}])


def test_parse_latest() -> None:
    m = parse_latest(latest_payload())
    assert m.fund_house == "Sample Mutual Fund"
    assert m.nav == Decimal("12.34500")
    assert m.nav_date == date(2026, 12, 4)


def test_parse_latest_rejects_bad_navs() -> None:
    assert parse_latest(latest_payload(nav="0")).nav is None
    assert parse_latest(latest_payload(nav="N.A.")).nav is None
    with pytest.raises(SourceDataError):
        parse_latest({"data": []})


def _client(handler: httpx.MockTransport) -> tuple[PoliteClient, list[float]]:
    slept: list[float] = []
    return (
        PoliteClient(UA, min_interval_s=0, transport=handler, sleep=slept.append),
        slept,
    )


def test_client_retries_then_succeeds() -> None:
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        assert request.headers["User-Agent"] == UA
        if calls["n"] < 3:
            return httpx.Response(503)
        return httpx.Response(200, json=latest_payload())

    http, slept = _client(httpx.MockTransport(handler))
    meta = MfapiClient(http, base_url="https://example.test").latest(900001)
    assert meta is not None and meta.code == 900001
    assert calls["n"] == 3
    assert len(slept) == 2  # backed off twice


def test_client_gives_up_and_says_so() -> None:
    http, _ = _client(httpx.MockTransport(lambda r: httpx.Response(500)))
    with pytest.raises(SourceUnavailable):
        MfapiClient(http, base_url="https://example.test").latest(1)


def test_unknown_scheme_is_none() -> None:
    http, _ = _client(
        httpx.MockTransport(lambda r: httpx.Response(200, json={"meta": {}, "data": []}))
    )
    assert MfapiClient(http, base_url="https://example.test").latest(1) is None


def test_throttle_spaces_requests() -> None:
    now = [0.0]
    slept: list[float] = []

    def sleep(s: float) -> None:
        slept.append(s)
        now[0] += s

    http = PoliteClient(
        UA,
        min_interval_s=0.5,
        transport=httpx.MockTransport(lambda r: httpx.Response(200, json=[])),
        sleep=sleep,
        clock=lambda: now[0],
    )
    for _ in range(3):
        http.get("https://example.test/mf")
    assert slept == [0.5, 0.5]
