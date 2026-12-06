from fastapi.testclient import TestClient

from overlap_api.config import Settings
from overlap_api.main import create_app

WEB = "http://localhost:3000"


def test_health(client: TestClient) -> None:
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_cors_allows_web_origin(client: TestClient) -> None:
    r = client.get("/health", headers={"Origin": WEB})
    assert r.headers.get("access-control-allow-origin") == WEB


def test_cors_rejects_other_origins(client: TestClient) -> None:
    r = client.get("/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in r.headers
    pre = client.options(
        "/health",
        headers={
            "Origin": "https://evil.example",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert pre.status_code == 400


def test_rate_limit(client: TestClient) -> None:
    codes = [client.get("/health").status_code for _ in range(7)]
    assert codes[:5] == [200] * 5
    assert codes[-1] == 429


def test_security_headers(client: TestClient) -> None:
    r = client.get("/health")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["referrer-policy"] == "no-referrer"


def test_docs_hidden_in_production() -> None:
    prod = TestClient(create_app(Settings(app_env="production", _env_file=None)))
    assert prod.get("/docs").status_code == 404
    assert prod.get("/openapi.json").status_code == 404


def test_cors_origins_parsing() -> None:
    s = Settings(web_origins=" https://a.example/ , https://b.example ", _env_file=None)
    assert s.cors_origins == ["https://a.example", "https://b.example"]


def test_rate_limit_resets_each_window() -> None:
    from overlap_api.ratelimit import FixedWindowLimiter, parse_limit

    now = [0.0]
    lim = FixedWindowLimiter(2, 60, clock=lambda: now[0])
    assert [lim.hit("a")[0] for _ in range(3)] == [True, True, False]
    assert lim.hit("b")[0] is True  # other clients unaffected
    now[0] = 61.0
    assert lim.hit("a")[0] is True
    assert parse_limit("120/minute") == (120, 60)


def test_rate_limit_spec_rejected() -> None:
    import pytest

    from overlap_api.ratelimit import parse_limit

    with pytest.raises(ValueError):
        parse_limit("lots")
