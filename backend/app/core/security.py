"""Request hardening: rate limiting and YouTube URL validation."""

import time
from collections import defaultdict
from collections.abc import Awaitable, Callable
from typing import Any
from urllib.parse import urlparse

from fastapi import Request, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse, Response

from app.core.logging import get_logger

logger = get_logger(__name__)

ALLOWED_SCHEMES = ("http", "https")
ALLOWED_HOSTS = ("youtube.com", "youtu.be")


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Sliding-window rate limiter scoped to the API surface.

    Static assets are exempt so a page reload cannot exhaust the API budget.
    """

    def __init__(
        self, app: Any, max_requests: int = 100, window_seconds: int = 60
    ) -> None:
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: dict[str, list[float]] = defaultdict(list)
        self._last_prune = time.monotonic()

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        if not request.url.path.startswith("/api"):
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        now = time.time()
        self._prune(now)

        recent = [
            stamp
            for stamp in self._requests[client_ip]
            if now - stamp < self.window_seconds
        ]
        self._requests[client_ip] = recent

        if len(recent) >= self.max_requests:
            logger.warning("Rate limit exceeded for %s", client_ip)
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={"detail": "Demasiadas solicitudes. Intenta más tarde."},
            )

        recent.append(now)
        return await call_next(request)

    def _prune(self, now: float) -> None:
        """Drop stale client buckets once per window to keep memory bounded."""
        if now - self._last_prune < self.window_seconds:
            return
        self._last_prune = now
        for client_ip in list(self._requests):
            fresh = [
                stamp
                for stamp in self._requests[client_ip]
                if now - stamp < self.window_seconds
            ]
            if fresh:
                self._requests[client_ip] = fresh
            else:
                del self._requests[client_ip]


def parse_urls(raw: str) -> list[str]:
    """Split a multiline URL field into unique, non-empty lines.

    Args:
        raw: Newline-separated URLs pasted by the user.

    Returns:
        Ordered list of unique trimmed URLs.
    """
    seen: set[str] = set()
    urls: list[str] = []
    for line in raw.splitlines():
        candidate = line.strip()
        if candidate and candidate not in seen:
            seen.add(candidate)
            urls.append(candidate)
    return urls


def validate_url(url: str) -> bool:
    """Return whether ``url`` is an http(s) YouTube URL.

    The host check is exact-or-subdomain, so lookalikes such as
    ``evilyoutube.com`` are rejected.

    Args:
        url: Candidate URL.

    Returns:
        True when the scheme and host are allowed.
    """
    parsed = urlparse(url)
    if parsed.scheme not in ALLOWED_SCHEMES:
        return False
    host = (parsed.hostname or "").lower()
    return any(host == allowed or host.endswith(f".{allowed}") for allowed in ALLOWED_HOSTS)


def invalid_urls(urls: list[str]) -> list[str]:
    """Return the URLs that fail :func:`validate_url`, preserving order."""
    return [url for url in urls if not validate_url(url)]
