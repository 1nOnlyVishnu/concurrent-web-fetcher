import asyncio
from pathlib import Path

from fetcher.output import save_results
from fetcher.pipeline import fetch_all


def main() -> None:
    urls = [
        line.strip()
        for line in Path("urls.txt").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    results = asyncio.run(fetch_all(urls))
    save_results(results)


if __name__ == "__main__":
    main()