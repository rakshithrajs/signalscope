"""Tests for article ingestion utilities."""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import Mock, patch

import requests

from src.data_ingestion import (
    _resolve_date_range,
    create_tables,
    fetch_from_newsdataio,
    generate_mock_articles,
    get_db_connection,
    save_articles,
)


def test_generate_mock_articles_returns_expected_size() -> None:
    """Validate mock article generation count.

    Args:
        None.

    Returns:
        None.
    """

    articles = generate_mock_articles(200)
    assert len(articles) == 200


def test_generate_mock_articles_contains_required_keys() -> None:
    """Validate the mock article payload shape.

    Args:
        None.

    Returns:
        None.
    """

    article = generate_mock_articles(1)[0]
    assert {"title", "description", "source", "publishedAt", "url"} <= set(article)


def test_save_articles_only_inserts_unique_urls(tmp_path) -> None:
    """Validate duplicate URLs are ignored on insert.

    Args:
        tmp_path: Temporary filesystem path fixture.

    Returns:
        None.
    """

    conn = get_db_connection(str(tmp_path / "test.db"))
    create_tables(conn)
    article = generate_mock_articles(1)[0]
    inserted = save_articles(conn, [article, article])
    assert inserted == 1


def test_generate_mock_articles_respects_requested_time_span() -> None:
    """Validate mock timestamps can span a larger historical window."""

    articles = generate_mock_articles(100, days_span=90)
    published_dates = [datetime.fromisoformat(item["publishedAt"]) for item in articles]
    oldest = min(published_dates)
    newest = max(published_dates)
    assert (newest - oldest).days >= 30


def test_resolve_date_range_returns_expected_bounds() -> None:
    """Validate the lookback helper produces stable ISO dates."""

    start_date, end_date = _resolve_date_range(
        90,
        now=datetime(2026, 4, 5, 12, 0, tzinfo=UTC),
    )
    assert start_date == "2026-01-05"
    assert end_date == "2026-04-05"


def test_fetch_from_newsdataio_archive_403_returns_empty_list() -> None:
    """Validate archive permission failures degrade cleanly."""

    response = Mock()
    response.status_code = 403
    http_error = requests.HTTPError("403 forbidden", response=response)

    with patch("src.data_ingestion.requests.get") as mock_get:
        mock_get.return_value.raise_for_status.side_effect = http_error
        articles = fetch_from_newsdataio(
            "artificial intelligence",
            "demo-key",
            from_date="2026-01-05",
            to_date="2026-04-05",
        )

    assert articles == []
