from unittest.mock import MagicMock

import pytest
from fastapi import Request
from starlette.responses import Response

from app.core.security import (
    RateLimitMiddleware,
    invalid_urls,
    parse_urls,
    validate_url,
)


class TestValidateUrl:
    @pytest.mark.parametrize(
        "url",
        [
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "https://youtube.com/watch?v=dQw4w9WgXcQ",
            "https://youtu.be/dQw4w9WgXcQ",
            "https://music.youtube.com/watch?v=dQw4w9WgXcQ",
            "https://www.music.youtube.com/playlist?list=PL123",
            "https://m.youtube.com/watch?v=dQw4w9WgXcQ",
        ],
    )
    def test_valid_youtube_urls(self, url):
        assert validate_url(url) is True

    @pytest.mark.parametrize(
        "url",
        [
            "https://evil.com/video",
            "https://google.com",
            "not-a-url",
            "https://youtube.evil.com/watch?v=123",
            "https://evilyoutube.com/watch?v=123",
            "ftp://youtube.com/video",
            "",
        ],
    )
    def test_invalid_urls(self, url):
        assert validate_url(url) is False


class TestUrlParsing:
    def test_parse_urls_trims_deduplicates_and_drops_empty_lines(self):
        raw = "  https://youtu.be/1 \n\nhttps://youtu.be/1\nhttps://youtu.be/2\n"
        assert parse_urls(raw) == ["https://youtu.be/1", "https://youtu.be/2"]

    def test_invalid_urls_preserves_order(self):
        urls = ["https://youtu.be/1", "https://evil.com", "https://youtu.be/2"]
        assert invalid_urls(urls) == ["https://evil.com"]


class TestRateLimitMiddleware:
    def _request(self, host: str) -> MagicMock:
        request = MagicMock(spec=Request)
        request.client.host = host
        request.url.path = "/api/health"
        return request

    async def _call_next(self, _request):
        return Response(content=b"OK", status_code=200)

    @pytest.mark.asyncio
    async def test_allows_requests_under_limit(self):
        middleware = RateLimitMiddleware(None, max_requests=5, window_seconds=60)
        request = self._request("127.0.0.1")

        for _ in range(5):
            response = await middleware.dispatch(request, self._call_next)
            assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_blocks_requests_over_limit(self):
        middleware = RateLimitMiddleware(None, max_requests=3, window_seconds=60)
        request = self._request("127.0.0.1")

        for _ in range(3):
            response = await middleware.dispatch(request, self._call_next)
            assert response.status_code == 200

        response = await middleware.dispatch(request, self._call_next)
        assert response.status_code == 429
        assert "Demasiadas solicitudes" in response.body.decode()

    @pytest.mark.asyncio
    async def test_different_ips_separate_limits(self):
        middleware = RateLimitMiddleware(None, max_requests=2, window_seconds=60)
        first = self._request("192.168.1.1")
        second = self._request("192.168.1.2")

        await middleware.dispatch(first, self._call_next)
        await middleware.dispatch(first, self._call_next)
        assert (await middleware.dispatch(second, self._call_next)).status_code == 200
        assert (await middleware.dispatch(first, self._call_next)).status_code == 429

    @pytest.mark.asyncio
    async def test_static_paths_are_exempt(self):
        middleware = RateLimitMiddleware(None, max_requests=1, window_seconds=60)
        request = self._request("127.0.0.1")
        request.url.path = "/assets/app.js"

        for _ in range(5):
            response = await middleware.dispatch(request, self._call_next)
            assert response.status_code == 200
