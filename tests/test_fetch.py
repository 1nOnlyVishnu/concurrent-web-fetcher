import asyncio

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

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        fetcher = WebFetcher(config)
        page = await fetcher.fetch_page(client, "https://example.com")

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

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        fetcher = WebFetcher(config)
        page = await fetcher.fetch_page(client, "https://example.com/missing")

    assert attempts == 1
    assert page.status == Status.HTTP_ERROR
    assert page.http_status == 404
    assert page.attempts == 1


@pytest.mark.asyncio
async def test_429_respects_retry_after() -> None:
    attempts = 0
    slept: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        slept.append(seconds)

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return httpx.Response(429, headers={"Retry-After": "2"})
        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            text="<html><body>OK</body></html>",
        )

    config = FetchConfig(
        max_attempts=3,
        requests_per_second=10000,
        respect_robots=False,
    )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        fetcher = WebFetcher(config, sleep=fake_sleep)
        page = await fetcher.fetch_page(client, "https://example.com/rate")

    assert page.status == Status.OK
    assert page.attempts == 2
    assert slept == [2.0]


@pytest.mark.asyncio
async def test_network_error_exhausts_retries() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    config = FetchConfig(
        max_attempts=3,
        backoff_base=0,
        requests_per_second=10000,
        respect_robots=False,
    )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        fetcher = WebFetcher(config)
        page = await fetcher.fetch_page(client, "https://example.com/down")

    assert page.status == Status.NETWORK_ERROR
    assert page.attempts == 3


@pytest.mark.asyncio
async def test_concurrency_never_exceeds_limit() -> None:
    in_flight = 0
    max_in_flight = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal in_flight, max_in_flight
        in_flight += 1
        max_in_flight = max(max_in_flight, in_flight)
        await asyncio.sleep(0.01)
        in_flight -= 1
        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            text="<html><body>OK</body></html>",
        )

    config = FetchConfig(
        max_concurrency=5,
        requests_per_second=10000,
        respect_robots=False,
    )
    urls = [f"https://example.com/page-{i}" for i in range(40)]

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        fetcher = WebFetcher(config)
        pages = await asyncio.gather(*(fetcher.fetch_page(client, url) for url in urls))

    assert len(pages) == 40
    assert all(p.status == Status.OK for p in pages)
    assert 1 < max_in_flight <= 5


@pytest.mark.asyncio
async def test_robots_txt_blocks_disallowed_path() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /private/\n")
        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            text="<html><body>Secret</body></html>",
        )

    config = FetchConfig(
        requests_per_second=10000,
        respect_robots=True,
    )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        fetcher = WebFetcher(config)
        page = await fetcher.fetch_page(client, "https://example.com/private/doc")

    assert page.status == Status.BLOCKED
    assert page.attempts == 0


@pytest.mark.asyncio
async def test_non_html_is_marked_not_html() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"content-type": "image/svg+xml"},
            content=b"<svg/>",
        )

    config = FetchConfig(
        requests_per_second=10000,
        respect_robots=False,
    )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        fetcher = WebFetcher(config)
        page = await fetcher.fetch_page(client, "https://example.com/logo.svg")

    assert page.status == Status.NOT_HTML
