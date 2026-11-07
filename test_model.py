from datetime import datetime, timezone

from fetcher.models import Page, FetchStatus

page = Page(
    url="https://example.com",
    status=FetchStatus.OK,
    attempts=1,
    fetched_at=datetime.now(timezone.utc),
    title="Example Domain",
    text="This is an example website.",
    status_code=200,
    elapsed_seconds=0.45
)

print(page.model_dump_json(indent=2))
