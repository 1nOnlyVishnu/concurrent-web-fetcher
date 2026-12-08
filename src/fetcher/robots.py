import asyncio
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx


class RobotsChecker:
    def __init__(self, user_agent: str) -> None:
        self.user_agent = user_agent
        self.cache: dict[str, RobotFileParser] = {}
        self.locks: dict[str, asyncio.Lock] = {}

    async def allowed(
        self,
        client: httpx.AsyncClient,
        url: str,
    ) -> bool:
        parsed = urlparse(url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"

        if robots_url not in self.locks:
            self.locks[robots_url] = asyncio.Lock()

        async with self.locks[robots_url]:
            if robots_url not in self.cache:
                parser = RobotFileParser()
                parser.set_url(robots_url)

                try:
                    response = await client.get(robots_url)

                    if response.status_code == 404:
                        parser.parse([])
                    elif response.status_code == 200:
                        parser.parse(response.text.splitlines())
                    else:
                        return False

                except httpx.RequestError:
                    return False

                self.cache[robots_url] = parser

            return self.cache[robots_url].can_fetch(
                self.user_agent,
                url,
            )
