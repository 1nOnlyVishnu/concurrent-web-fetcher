
import asyncio

import httpx


async def fetch_url(
    client: httpx.AsyncClient,
    semaphore: asyncio.Semaphore,
    url: str,
) -> None:
    """Fetch one URL while respecting the concurrency limit."""

    async with semaphore:
        try:
            response = await client.get(url)
            print(f"{response.status_code} - {url}")

        except httpx.TimeoutException:
            print(f"TIMEOUT - {url}")

        except httpx.RequestError as error:
            print(f"REQUEST ERROR - {url}: {error}")


async def main() -> None:
    """Fetch multiple URLs concurrently."""

    urls = [
        "https://example.com",
        "https://httpbin.org/get",
        "https://www.python.org",
    ]

    # Allow a maximum of 10 concurrent requests.
    semaphore = asyncio.Semaphore(10)

    # Reuse one HTTP client for all requests.
    async with httpx.AsyncClient(
        timeout=10.0,
        follow_redirects=True,
    ) as client:

        tasks = [
            fetch_url(client, semaphore, url)
            for url in urls
        ]

        await asyncio.gather(*tasks)


if __name__ == "__main__":
    asyncio.run(main())
