"""A polite HTTP client for data sources: one request at a time, throttled, retried."""

import time
from collections.abc import Callable
from dataclasses import dataclass, field

import httpx

RETRY_STATUS = frozenset({429, 500, 502, 503, 504})


class SourceUnavailable(RuntimeError):
    """The source could not be reached or kept failing. Jobs must stop, not substitute data."""


@dataclass
class PoliteClient:
    user_agent: str
    min_interval_s: float = 0.5  # at most 2 requests a second
    max_attempts: int = 4
    timeout_s: float = 30.0
    sleep: Callable[[float], None] = time.sleep
    clock: Callable[[], float] = time.monotonic
    transport: httpx.BaseTransport | None = None
    _last: float = field(default=-1e9, init=False)
    _client: httpx.Client | None = field(default=None, init=False)

    def _http(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(
                headers={"User-Agent": self.user_agent, "Accept": "application/json"},
                timeout=self.timeout_s,
                follow_redirects=True,
                transport=self.transport,
            )
        return self._client

    def _wait_turn(self) -> None:
        gap = self.clock() - self._last
        if gap < self.min_interval_s:
            self.sleep(self.min_interval_s - gap)
        self._last = self.clock()

    def get(self, url: str, params: dict[str, str | int] | None = None) -> httpx.Response:
        last_error = ""
        for attempt in range(1, self.max_attempts + 1):
            self._wait_turn()
            try:
                r = self._http().get(url, params=params)
            except httpx.TransportError as e:
                last_error = f"{type(e).__name__}: {e}"
            else:
                if r.status_code not in RETRY_STATUS:
                    return r
                last_error = f"HTTP {r.status_code}"
                retry_after = r.headers.get("Retry-After", "")
                if retry_after.isdigit():
                    self.sleep(min(int(retry_after), 120))
            if attempt < self.max_attempts:
                self.sleep(min(2**attempt, 30))
        raise SourceUnavailable(f"{url} failed after {self.max_attempts} attempts ({last_error})")

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None
