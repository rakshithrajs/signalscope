"""Tests for trend aggregation utilities."""

from __future__ import annotations

import pandas as pd

from src.trends import compute_sentiment_over_time


def test_compute_sentiment_over_time_handles_mixed_timestamp_formats() -> None:
    """Validate mixed timestamp formats do not collapse trend aggregation."""

    df = pd.DataFrame(
        {
            "published_at": [
                "2026-04-05 02:46:51",
                "2026-04-01T07:48:16.461573+00:00",
            ],
            "sentiment_label": ["positive", "negative"],
            "vader_compound": [0.7, -0.2],
        }
    )
    df["published_at"] = pd.to_datetime(
        df["published_at"],
        utc=True,
        errors="coerce",
        format="mixed",
    )
    df["date"] = df["published_at"].dt.date

    sentiment = compute_sentiment_over_time(df)

    assert len(sentiment) == 2
    assert sentiment["date"].astype(str).tolist() == ["2026-04-01", "2026-04-05"]
