
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class FetcherConfig:
    max_concurrency: int = 10
    requests_per_second: float = 10.0
    timeout_seconds: float = 10.0
    max_attempts: int = 4
    backoff_base: float = 0.5
    backoff_max: float = 8.0
    cleaning_processes: int = 4
    user_agent: str = "ConcurrentWebFetcher/1.0"
