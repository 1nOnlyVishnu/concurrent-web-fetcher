import asyncio
import httpx

async def fetch_page(client: httpx.AsyncClient, url: str)-> None:
    try:
        response = await client.get(url)
        print(f"{response.status_code} - {url}")
    except httpx.RequestError as error:
        print(f"Request Failed - {url}: {error}")

async def main()-> None:
    urls: list[str] = [
    "https://www.python.org",
    "https://httpbin.org/html",
    "https://docs.python.org/3/library/asyncio.html",
    "https://www.wikipedia.org",
    "https://github.com",
    "https://pypi.org",
    "https://fastapi.tiangolo.com",
    "https://www.djangoproject.com",
    "https://www.google.com",
    "https://www.microsoft.com",
    "https://www.mozilla.org",
    "https://www.openai.com",
    "https://www.apple.com",
    "https://www.ubuntu.com",
    "https://realpython.com",
    "https://developer.mozilla.org",
    "https://www.cloudflare.com",
    "https://www.postgresql.org",
    "https://redis.io",
    "https://www.docker.com",
    ]

    async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
        await asyncio.gather(
            *(fetch_page(client, url) for url in urls)
        )


if __name__ == "__main__":
    asyncio.run(main())