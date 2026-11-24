import asyncio
import time
from urllib.parse import urlparse


class HostRateLimiter:
    def __init__(self, requests_per_second: float) -> None:
        if requests_per_second <= 0:
            raise ValueError("Requests per second must be positive")

        self.interval = 1.0 / requests_per_second
        self.next_request: dict[str, float] = {}
        self.locks: dict[str, asyncio.Lock] = {}

    async def wait(self, url: str) -> None:
        host = urlparse(url).netloc

        if host not in self.locks:
            self.locks[host] = asyncio.Lock()

        async with self.locks[host]:
            now = time.monotonic()
            scheduled = self.next_request.get(host, now)

            self.next_request[host] = (
                max(now, scheduled) + self.interval
            )

        delay = max(0.0, scheduled - now)

        if delay > 0:
            await asyncio.sleep(delay)