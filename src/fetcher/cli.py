
import asyncio
import json
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from fetcher.output import save_results
from fetcher.pipeline import fetch_all

app = typer.Typer(help="Concurrent Web Fetcher")
console = Console()


@app.command()
def fetch(
    input_file: str = "urls.txt",
    output_file: str = "results.jsonl",
)-> None:
    """Fetch URLs concurrently and save results."""

    path = Path(input_file)

    if not path.exists():
        console.print(f"[red]File not found: {input_file}[/red]")
        raise typer.Exit(code=1)

    urls = [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    if not urls:
        console.print("[yellow]No URLs found.[/yellow]")
        raise typer.Exit()

    results = asyncio.run(fetch_all(urls))
    save_results(results, output_file)

    console.print(f"[green]Processed {len(results)} URLs.[/green]")


@app.command()
def stats(
    input_file: str = "results.jsonl",
)-> None:
    """Display statistics from a JSONL results file."""

    path = Path(input_file)

    if not path.exists():
        console.print("[red]Results file not found.[/red]")
        raise typer.Exit(code=1)

    counts: dict[str, int] = {}

    with path.open(encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue

            record = json.loads(line)
            status = record["status"]
            counts[status] = counts.get(status, 0) + 1

    table = Table(title="Fetcher Statistics")
    table.add_column("Status")
    table.add_column("Count", justify="right")

    for status, count in counts.items():
        table.add_row(status, str(count))

    console.print(table)


if __name__ == "__main__":
    app()
