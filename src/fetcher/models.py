from datetime import datetime
from pydantic import BaseModel
from enum import StrEnum


class Status(StrEnum):
    OK = "ok"
    HTTP_ERROR = "http_error" # 4xx or 5xx
    NETWORK_ERROR = "network_error" 
    BLOCKED = "blocked_by_robots"
    NOT_HTML = "not_html"

class Page(BaseModel):
    url: str
    status: Status
    attempts: int
    elapsed_ms: int
    fetched_at: datetime
    http_status: int | None = None
    final_url: str | None = None
    title: str | None = None
    text: str | None = None
    word_count: int | None = None
    error: str | None = None