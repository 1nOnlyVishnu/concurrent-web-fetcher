
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import httpx


class RobotsChecker:
    def __init__(self, user_agent: str):
        self.user_agent = user_agent
        self.cache: dict[str, RobotFileParser | None] = {}

    async def can_fetch(
        self,
        client: httpx.AsyncClient,
        url: str,
    ) -> bool:
        parts = urlsplit(url)
        base_url = f"{parts.scheme}://{parts.netloc}"
        robots_url = f"{base_url}/robots.txt"

        if base_url not in self.cache:
            try:
                response = await client.get(robots_url)

                if response.status_code == 404:
                    self.cache[base_url] = None

                elif response.status_code == 200:
                    robots_parser = RobotFileParser()
                    robots_parser.parse(response.text.splitlines())
                    self.cache[base_url] = robots_parser

                else:
                    return False

            except httpx.RequestError:
                return False

        # parser = self.cache[base_url]
        cached_parser = self.cache[base_url]

        if cached_parser is None:
            return True

        return cached_parser.can_fetch(self.user_agent, url)

        
