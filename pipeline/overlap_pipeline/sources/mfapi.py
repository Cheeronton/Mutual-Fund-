"""mfapi.in client for pipeline jobs. Parsing lives in overlap_api.sources.mfapi."""

import hashlib
import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from overlap_api.sources.mfapi import (
    SOURCE,
    ListedScheme,
    SchemeMeta,
    SourceDataError,
    parse_latest,
    parse_list,
    parse_nav_date,
)

from overlap_pipeline.http import PoliteClient, SourceUnavailable

__all__ = [
    "SOURCE",
    "ListedScheme",
    "MfapiClient",
    "SchemeMeta",
    "SourceDataError",
    "parse_latest",
    "parse_list",
    "parse_nav_date",
]


@dataclass
class MfapiClient:
    http: PoliteClient
    base_url: str = "https://api.mfapi.in"
    cache_dir: Path | None = None

    def list_schemes(self) -> tuple[list[ListedScheme], str]:
        """Returns the full list and the SHA-256 of the raw response."""
        r = self.http.get(f"{self.base_url}/mf", params={"limit": 100000, "offset": 0})
        if r.status_code != 200:
            raise SourceUnavailable(f"scheme list returned HTTP {r.status_code}")
        raw = r.content
        digest = hashlib.sha256(raw).hexdigest()
        if self.cache_dir is not None:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            (self.cache_dir / f"mf-list-{date.today().isoformat()}-{digest[:12]}.json").write_bytes(
                raw
            )
        return parse_list(json.loads(raw)), digest

    def latest(self, code: int) -> SchemeMeta | None:
        """None if the source has no such scheme."""
        r = self.http.get(f"{self.base_url}/mf/{code}/latest")
        if r.status_code == 404:
            return None
        if r.status_code != 200:
            raise SourceUnavailable(f"scheme {code} returned HTTP {r.status_code}")
        payload = json.loads(r.content)
        if isinstance(payload, dict) and not payload.get("meta"):
            return None
        return parse_latest(payload)
