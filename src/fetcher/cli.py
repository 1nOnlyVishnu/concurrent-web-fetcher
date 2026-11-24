# import typer

# app = typer.Typer()

# @app.command()

# def main() -> None:
#     typer.echo("Concurrent web fetcher")

# if __name__ == "__main__":
#     app()

import asyncio
import logging
from pathlib import Path
from urllib.parse import urlparse

import typer
from rich.console import Console

from fetcher.config import FetchConfig
from fetcher.fetch import fetch_all
from fetcher.output import save_jsonl, setup_logging

app = typer.Typer()
console = Console()


@app.command()
def main(
    urls_file: Path = typer.Argument(..., exists=True, readable=True),
    output: Path = typer.Option(
        Path("results.jsonl"), "--output", "-o"
    ),
    log_file: Path = typer.Option(
        Path("fetcher.log"), "--log-file"
    ),
    concurrency: int = typer.Option(10, min=1),
    requests_per_second: float = typer.Option(2.0, min=0.1),
) -> None:
    setup_logging(log_file)

    urls = [
        line.strip()
        for line in urls_file.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]

    # Remove duplicates while preserving order.
    urls = list(dict.fromkeys(urls))

    # Skip SVG image URLs.
    urls = [
        url for url in urls
        if not urlparse(url).path.lower().endswith(".svg")
    ]

    config = FetchConfig(
        max_concurrency=concurrency,
        requests_per_second=requests_per_second,
    )

    pages = asyncio.run(fetch_all(urls, config))
    save_jsonl(pages, output)

    successful = sum(page.status.value == "ok" for page in pages)

    console.print(f"Fetched {len(pages)} pages")
    console.print(f"Successful: {successful}")
    console.print(f"Saved results to: {output}")
    console.print(f"Saved logs to: {log_file}")

    logging.shutdown()


if __name__ == "__main__":
    app()