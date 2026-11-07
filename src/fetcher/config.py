
from dataclasses import dataclass
from pydantic import Field

DEFAULT_USER_AGENT = "vishnu-bot/0.1 (+https://github.com/1nOnlyVishnu/concurrent-web-fetcher)"

@dataclass(frozen=True, slots=True)
class FetcherConfig:
    max_concurrency: int = 10
    requests_per_second: float = 10.0 
    timeout_seconds: float = 10.0
    max_attempts: int = 4 # 1 try + 3 retries
    backoff_base: float = 0.5 # first retry
    backoff_max: float = 8.0 # no waiting longer than this
    cleaning_processes: int = 4 # turns html to text
    respect_robots: bool = Field(default = False)
    user_agent: str = "ConcurrentWebFetcher/1.0"
