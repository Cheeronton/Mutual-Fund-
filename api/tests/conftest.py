from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from overlap_api.config import Settings
from overlap_api.db.session import make_engine
from overlap_api.main import create_app
from overlap_api.sample import load_sample
from overlap_api.sources.mfapi import SchemeMeta


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        app_env="test",
        web_origins="http://localhost:3000",
        rate_limit_default="5/minute",
        database_url=f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
        _env_file=None,
    )


@pytest.fixture
def client(settings: Settings) -> TestClient:
    return TestClient(create_app(settings))


@pytest.fixture
def sample_settings(tmp_path: Path) -> Settings:
    url = f"sqlite:///{(tmp_path / 'sample.db').as_posix()}"
    load_sample(make_engine(url))
    return Settings(
        app_env="test", database_url=url, rate_limit_default="1000/minute", _env_file=None
    )


@pytest.fixture
def fetched() -> list[int]:
    return []


@pytest.fixture
def sample_client(sample_settings: Settings, fetched: list[int]) -> TestClient:
    def fake_fetch(code: int) -> SchemeMeta | None:
        fetched.append(code)
        return None

    return TestClient(create_app(sample_settings, nav_fetcher=fake_fetch))
