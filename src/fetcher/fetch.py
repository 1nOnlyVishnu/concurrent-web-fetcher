# import asyncio
# import httpx

# async def fetch_page(client: httpx.AsyncClient, url: str, attempts: int = 3)-> None:
#     for attempt in range(1, attempts + 1):
#         try:
#             response = await client.get(url)
#             if response.status_code in (429,503):
#                 print(f"Retrying {url} - Status: {response.status_code}")
#                 continue      
#             print(f"{response.status_code} - {url}")
#             break    
#         except httpx.RequestError as error:
#             print(f"Request Failed on Attempt {attempt} - {url} : {error}")

# async def main()-> None:
#     urls: list[str] = [
#     "https://www.python.org",
#     "https://httpbin.org/html",
#     "https://docs.python.org/3/library/asyncio.html",
#     "https://www.wikipedia.org",
#     "https://github.com",
#     "https://pypi.org",
#     "https://fastapi.tiangolo.com",
#     "https://www.djangoproject.com",
#     "https://www.google.com",
#     "https://www.microsoft.com",
#     "https://www.mozilla.org",
#     "https://www.openai.com",
#     "https://www.apple.com",
#     "https://www.ubuntu.com",
#     "https://realpython.com",
#     "https://developer.mozilla.org",
#     "https://www.cloudflare.com",
#     "https://www.postgresql.org",
#     "https://redis.io",
#     "https://www.docker.com",
#     ]

#     async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
#         await asyncio.gather(
#             *(fetch_page(client, url) for url in urls)
#         )


# if __name__ == "__main__":
#     asyncio.run(main())

import asyncio
import logging
import random
import time

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse

import httpx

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
            now = datetime.now(timezone.utc)
            return max(0.0, (retry_date - now).total_seconds())
        except (TypeError, ValueError, OverflowError):
            return None


class WebFetcher:
    def __init__(self, config: FetchConfig) -> None:
        self.config = config
        self.semaphore = asyncio.Semaphore(config.max_concurrency)
        self.rate_limiter = HostRateLimiter(
            config.requests_per_second
        )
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
                url=url,
                status=status,
                attempts=attempts,
                elapsed_ms=int((time.monotonic() - started) * 1000),
                fetched_at=datetime.now(timezone.utc),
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
                    content_type = response.headers.get(
                        "content-type", ""
                    ).lower()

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

                retry_after = get_retry_after(
                    response.headers.get("Retry-After")
                )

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

            wait_time = (
                retry_after
                if retry_after is not None
                else random.uniform(0, max_wait)
            )

            reason = (
                f"Network error: {network_error}"
                if network_error is not None
                else f"HTTP {response.status_code}"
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

            await asyncio.sleep(wait_time)

        return make_page(
            Status.NETWORK_ERROR,
            self.config.max_attempts,
            error="Unexpected retry loop exit",
        )


async def fetch_all(urls: list[str], config: FetchConfig) -> list[Page]:
    headers = {"User-Agent": config.user_agent}

    async with httpx.AsyncClient(
        timeout=config.timeout_seconds,
        follow_redirects=True,
        headers=headers,
    ) as client:
        fetcher = WebFetcher(config)

        return await asyncio.gather(
            *(fetcher.fetch_page(client, url) for url in urls)
        )