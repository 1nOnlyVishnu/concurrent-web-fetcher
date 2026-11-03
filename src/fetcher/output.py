from pathlib import Path

from fetcher.models import Page


def save_results(pages: list[Page], output_file: str = "results.jsonl") -> None:
    """Save each page as one JSON line."""

    path = Path(output_file)

    with path.open("w", encoding="utf-8") as file:
        for page in pages:
            file.write(page.model_dump_json() + "\n")

    print(f"Saved {len(pages)} results to {path}")
