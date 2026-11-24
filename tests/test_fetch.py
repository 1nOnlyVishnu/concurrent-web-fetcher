import httpx
import pytest

from fetcher.config import FetchConfig
from fetcher.fetch import WebFetcher
from fetcher.models import Status


@pytest.mark.asyncio
async def test_retries_503_then_succeeds() -> None:
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1

        if attempts < 3:
            return httpx.Response(503)

        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            text="<html><title>Test</title><body>Hello</body></html>",
        )

    config = FetchConfig(
        max_attempts=4,
        backoff_base=0,
        requests_per_second=10000,
        respect_robots=False,
    )

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(handler)
    ) as client:
        fetcher = WebFetcher(config)
        page = await fetcher.fetch_page(
            client,
            "https://example.com",
        )

    assert attempts == 3
    assert page.status == Status.OK
    assert page.attempts == 3
    assert page.title == "Test"


@pytest.mark.asyncio
async def test_404_is_not_retried() -> None:
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(404)

    config = FetchConfig(
        max_attempts=4,
        requests_per_second=10000,
        respect_robots=False,
    )

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(handler)
    ) as client:
        fetcher = WebFetcher(config)
        page = await fetcher.fetch_page(
            client,
            "https://example.com/missing",
        )

    assert attempts == 1
    assert page.status == Status.HTTP_ERROR
    assert page.attempts == 1