# Concurrent Web Fetcher

A Python-based asynchronous web scraper that fetches multiple URLs concurrently, respects website crawling rules, applies per-host rate limiting, retries transient failures, and stores results in JSONL format.

## Features

- Asynchronous HTTP requests using HTTPX
- Configurable concurrency using asyncio Semaphore
- Per-host rate limiting
- robots.txt compliance
- Retry mechanism with exponential backoff
- HTML content extraction using BeautifulSoup
- Structured results using Pydantic
- JSONL output
- CLI commands using Typer and Rich
- Tests using pytest
- Static type checking using mypy
- Code quality checks using Ruff

## Tech Stack

Python, asyncio, HTTPX, BeautifulSoup, Pydantic, Typer, Rich, pytest, mypy, Ruff.

## Installation

```bash
git clone https://github.com/1nOnlyVishnu/concurrent-web-fetcher.git
cd Concurrent-web-fetcher

python -m venv .venv
.venv\Scripts\activate

pip install -r requirements-dev.txt
pip install -e .
```

## Usage

Create a `urls.txt` file with one URL per line.

Fetch pages:

```bash
fetcher fetch
```

View statistics:

```bash
fetcher stats
```

## Development Checks

```bash
python -m pytest tests/ -v
python -m ruff check src tests
python -m mypy src
```

## Output

Results are saved in `results.jsonl`, with one JSON record per URL.

## Project Status

Core asynchronous fetching pipeline implemented. Further improvements include benchmarking, process-pool HTML cleaning, expanded test coverage, and continuous integration.
