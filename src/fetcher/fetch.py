import asyncio
import logging
import random
import time

# from urllib.parse import urlparse
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

import httpx
from pydantic import HttpUrl

from fetcher.clean import clean_html
from fetcher.config import FetchConfig
from fetcher.models import Page, Status
from fetcher.rate_limit import HostRateLimiter
from fetcher.robots import RobotsChecker

logger = logging.getLogger(__name__)

RETRY_STATUS_CODES = {429, 503}


def get_retry_after(value: str | None) -> float | None:
    if value is None:
        return None

    try:
        return max(0.0, float(value))
    except ValueError:
        try:
            retry_date = parsedate_to_datetime(value)
            now = datetime.now(UTC)
            return max(0.0, (retry_date - now).total_seconds())
        except (TypeError, ValueError, OverflowError):
            return None


SleepFn = Callable[[float], Awaitable[None]]


class WebFetcher:
    def __init__(
        self,
        config: FetchConfig,
        sleep: SleepFn = asyncio.sleep,
    ) -> None:
        self.config = config
        self._sleep = sleep
        self.semaphore = asyncio.Semaphore(config.max_concurrency)
        self.rate_limiter = HostRateLimiter(config.requests_per_second)
        self.robots = RobotsChecker(config.user_agent)

    async def fetch_page(
        self,
        client: httpx.AsyncClient,
        url: str,
    ) -> Page:
        started = time.monotonic()

        def make_page(
            status: Status,
            attempts: int,
            http_status: int | None = None,
            final_url: str | None = None,
            title: str | None = None,
            text: str | None = None,
            error: str | None = None,
        ) -> Page:
            return Page(
                url=HttpUrl(url),
                status=status,
                attempts=attempts,
                elapsed_ms=int((time.monotonic() - started) * 1000),
                fetched_at=datetime.now(UTC),
                http_status=http_status,
                final_url=final_url,
                title=title,
                text=text,
                word_count=len(text.split()) if text else None,
                error=error,
            )

        if self.config.respect_robots:
            allowed = await self.robots.allowed(client, url)

            if not allowed:
                logger.warning(
                    "Blocked by robots.txt",
                    extra={"url": url},
                )
                return make_page(Status.BLOCKED, 0)

        for attempt in range(1, self.config.max_attempts + 1):
            retry_after: float | None = None
            response: httpx.Response | None = None
            network_error: str | None = None

            try:
                # The semaphore is released before retry sleeping.
                async with self.semaphore:
                    await self.rate_limiter.wait(url)
                    response = await client.get(url)

                if response.status_code not in RETRY_STATUS_CODES:
                    content_type = response.headers.get("content-type", "").lower()

                    if response.status_code >= 400:
                        return make_page(
                            Status.HTTP_ERROR,
                            attempt,
                            response.status_code,
                            str(response.url),
                            error=f"HTTP {response.status_code}",
                        )

                    if "text/html" not in content_type:
                        return make_page(
                            Status.NOT_HTML,
                            attempt,
                            response.status_code,
                            str(response.url),
                        )

                    title, text = clean_html(response.text)

                    logger.info(
                        "Page fetched successfully",
                        extra={"url": url, "attempt": attempt},
                    )

                    return make_page(
                        Status.OK,
                        attempt,
                        response.status_code,
                        str(response.url),
                        title,
                        text,
                    )

                retry_after = get_retry_after(response.headers.get("Retry-After"))

            except httpx.RequestError as error:
                network_error = str(error)

            if attempt == self.config.max_attempts:
                if network_error is not None:
                    logger.error(
                        "Network request exhausted retries",
                        extra={"url": url, "attempt": attempt},
                    )
                    return make_page(
                        Status.NETWORK_ERROR,
                        attempt,
                        error=network_error,
                    )

                return make_page(
                    Status.HTTP_ERROR,
                    attempt,
                    response.status_code if response else None,
                    error="Retry limit reached",
                )

            max_wait = min(
                self.config.backoff_base * (2 ** (attempt - 1)),
                self.config.backoff_max,
            )

            wait_time = retry_after if retry_after is not None else random.uniform(0, max_wait)

            reason = (
                f"Network error: {network_error}"
                if network_error is not None
                else f"HTTP {response.status_code if response else 'unknown'}"
            )

            logger.warning(
                "Retrying request",
                extra={
                    "url": url,
                    "attempt": attempt,
                    "reason": reason,
                    "sleep_time": wait_time,
                },
            )

            await self._sleep(wait_time)

        return make_page(
            Status.NETWORK_ERROR,
            self.config.max_attempts,
            error="Unexpected retry loop exit",
        )


async def fetch_all(
    urls: list[str],
    config: FetchConfig,
    *,
    transport: httpx.AsyncBaseTransport | None = None,
    sleep: SleepFn = asyncio.sleep,
) -> list[Page]:
    headers = {"User-Agent": config.user_agent}

    async with httpx.AsyncClient(
        timeout=config.timeout_seconds,
        follow_redirects=True,
        headers=headers,
        transport=transport,
    ) as client:
        fetcher = WebFetcher(config, sleep=sleep)

        return await asyncio.gather(*(fetcher.fetch_page(client, url) for url in urls))
