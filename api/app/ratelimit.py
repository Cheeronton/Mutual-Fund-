"""Per-client fixed-window rate limiting.

In-memory, so it only holds for a single API process. Swap the store for a
shared one (e.g. Redis) before running several processes; see docs/decisions.
"""

import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from threading import Lock

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

_UNITS = {"second": 1, "minute": 60, "hour": 3600, "day": 86400}
_SPEC = re.compile(r"^\s*(\d+)\s*/\s*(second|minute|hour|day)\s*$")


def parse_limit(spec: str) -> tuple[int, int]:
    """'120/minute' -> (120, 60)."""
    m = _SPEC.match(spec)
    if not m:
        raise ValueError(f"Rate limit must look like '120/minute', got {spec!r}")
    return int(m.group(1)), _UNITS[m.group(2)]


@dataclass
class FixedWindowLimiter:
    limit: int
    window_s: int
    clock: Callable[[], float] = time.monotonic
    _hits: dict[str, tuple[int, int]] = field(default_factory=dict)
    _lock: Lock = field(default_factory=Lock)

    def hit(self, key: str) -> tuple[bool, int]:
        """Record one request. Returns (allowed, seconds until the window resets)."""
        now = self.clock()
        window = int(now // self.window_s)
        reset_in = int(self.window_s - (now % self.window_s)) or 1
        with self._lock:
            w, count = self._hits.get(key, (window, 0))
            if w != window:
                w, count = window, 0
            count += 1
            self._hits[key] = (w, count)
            if len(self._hits) > 50_000:  # drop stale windows so memory stays bounded
                self._hits = {k: v for k, v in self._hits.items() if v[0] == window}
        return count <= self.limit, reset_in


class RateLimitMiddleware:
    def __init__(self, app: ASGIApp, limiter: FixedWindowLimiter, exempt: frozenset[str]) -> None:
        self.app = app
        self.limiter = limiter
        self.exempt = exempt

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"] in self.exempt or scope["method"] == "OPTIONS":
            await self.app(scope, receive, send)
            return
        client = scope.get("client")
        key = client[0] if client else "unknown"
        allowed, reset_in = self.limiter.hit(key)
        if not allowed:
            response = JSONResponse(
                {"detail": "Too many requests. Please wait a moment and try again."},
                status_code=429,
                headers={"Retry-After": str(reset_in)},
            )
            await response(scope, receive, send)
            return
        await self.app(scope, receive, send)
