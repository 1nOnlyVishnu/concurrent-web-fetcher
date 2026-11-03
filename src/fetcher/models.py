from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel


class FetchStatus(StrEnum):
    OK = "ok"
    HTTP_ERROR = "http_error"
    NETWORK_ERROR = "network_error"
    BLOCKED = "blocked"
    NOT_HTML = "not_html"


class Page(BaseModel):
    url: str
    status: FetchStatus
    attempts: int
    fetched_at: datetime

    title: str | None = None
    text: str | None = None
    status_code: int | None = None
    elapsed_seconds: float = 0.0




