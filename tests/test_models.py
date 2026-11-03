from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from fetcher.models import FetchStatus, Page


def test_valid_page() -> None:
    page = Page(
        url="https://example.com",
        status=FetchStatus.OK,
        attempts=1,
        fetched_at=datetime.now(UTC),
        status_code=200,
    )
    assert page.status == FetchStatus.OK


def test_invalid_status() -> None:
    with pytest.raises(ValidationError):
        Page(
            url="https://example.com",
            status="invalid",
            attempts=1,
            fetched_at=datetime.now(UTC),
        )