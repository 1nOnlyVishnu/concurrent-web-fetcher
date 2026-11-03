
import asyncio
from datetime import UTC, datetime
from urllib.parse import urlsplit

import httpx

from fetcher.cleaner import clean_html
from fetcher.config import FetcherConfig
from fetcher.limiter import HostRateLimiter
from fetcher.models import FetchStatus, Page
from fetcher.robots import RobotsChecker


async def fetch_one(
    url: str,
    client: httpx.AsyncClient,
    config: FetcherConfig,
    semaphore: asyncio.Semaphore,
    robots: RobotsChecker,
    limiter: HostRateLimiter,
) -> Page:

    start = asyncio.get_running_loop().time()

    async def result(
    status: FetchStatus,
    attempts: int,
    title: str | None = None,
    text: str | None = None,
    code: int | None = None,
) -> Page:
        return Page(
            url=url,
            status=status,
            attempts=attempts,
            fetched_at=datetime.now(UTC),
            title=title,
            text=text,
            status_code=code,
            elapsed_seconds=asyncio.get_running_loop().time() - start,
        )

    if not await robots.can_fetch(client, url):
        return await result(FetchStatus.BLOCKED, 0)

    host = urlsplit(url).netloc

    for attempt in range(1, config.max_attempts + 1):
        try:
            await limiter.wait(host)

            async with semaphore:
                response = await client.get(url)

            if response.status_code == 429 or response.status_code >= 500:
                if attempt == config.max_attempts:
                    return await result(
                        FetchStatus.HTTP_ERROR, attempt,
                        code=response.status_code,
                    )

                delay = min(
                    config.backoff_base * (2 ** (attempt - 1)),
                    config.backoff_max,
                )
                await asyncio.sleep(delay)
                continue

            if response.status_code >= 400:
                return await result(
                    FetchStatus.HTTP_ERROR, attempt,
                    code=response.status_code,
                )

            content_type = response.headers.get("content-type", "")

            if "text/html" not in content_type.lower():
                return await result(
                    FetchStatus.NOT_HTML, attempt,
                    code=response.status_code,
                )

            title, text = clean_html(response.text)

            return await result(
                FetchStatus.OK, attempt,
                title=title, text=text,
                code=response.status_code,
            )

        except httpx.RequestError:
            if attempt == config.max_attempts:
                return await result(FetchStatus.NETWORK_ERROR, attempt)

            delay = min(
                config.backoff_base * (2 ** (attempt - 1)),
                config.backoff_max,
            )
            await asyncio.sleep(delay)

    return await result(FetchStatus.NETWORK_ERROR, config.max_attempts)


async def fetch_all(urls: list[str]) -> list[Page]:
    config = FetcherConfig()

    semaphore = asyncio.Semaphore(config.max_concurrency)
    robots = RobotsChecker(config.user_agent)
    limiter = HostRateLimiter(config.requests_per_second)

    async with httpx.AsyncClient(
        timeout=config.timeout_seconds,
        follow_redirects=True,
        headers={"User-Agent": config.user_agent},
    ) as client:
        return await asyncio.gather(
            *[
                fetch_one(
                    url, client, config,
                    semaphore, robots, limiter,
                )
                for url in urls
            ]
        )
