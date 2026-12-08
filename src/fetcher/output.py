import json
import logging
from pathlib import Path

from fetcher.models import Page


class JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        data = {
            "level": record.levelname,
            "message": record.getMessage(),
        }

        for key in ("url", "attempt", "reason", "sleep_time"):
            if hasattr(record, key):
                data[key] = getattr(record, key)

        return json.dumps(data)


def setup_logging(log_file: Path) -> None:
    handler = logging.FileHandler(log_file, encoding="utf-8")
    handler.setFormatter(JSONFormatter())

    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    logger.addHandler(handler)


def save_jsonl(pages: list[Page], output_file: Path) -> None:
    with output_file.open("w", encoding="utf-8") as file:
        for page in pages:
            file.write(page.model_dump_json() + "\n")
