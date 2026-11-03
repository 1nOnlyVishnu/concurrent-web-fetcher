
import asyncio
import time


class HostRateLimiter:
    def __init__(self, requests_per_second: float):
        self.interval = 1.0 / requests_per_second
        self.host_locks: dict[str, asyncio.Lock] = {}
        self.last_request: dict[str, float] = {}

    async def wait(self, host: str) -> None:
        if host not in self.host_locks:
            self.host_locks[host] = asyncio.Lock()

        async with self.host_locks[host]:
            now = time.monotonic()
            last = self.last_request.get(host, 0.0)

            wait_time = self.interval - (now - last)

            if wait_time > 0:
                await asyncio.sleep(wait_time)

            self.last_request[host] = time.monotonic()
