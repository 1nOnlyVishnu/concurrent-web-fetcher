
import asyncio
import httpx

from fetcher.config import FetcherConfig
from fetcher.robots import RobotsChecker


async def main():
    config = FetcherConfig()
    checker = RobotsChecker(config.user_agent)

    async with httpx.AsyncClient(timeout=10) as client:
        url = "https://www.python.org/"

        allowed = await checker.can_fetch(client, url)

        print("Allowed:", allowed)


if __name__ == "__main__":
    asyncio.run(main())
