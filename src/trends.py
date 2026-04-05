"""Trend detection and aggregate reporting utilities."""

from __future__ import annotations

import logging
import sqlite3
from collections import Counter
from datetime import UTC, datetime, timedelta

import pandas as pd

from config.settings import DB_PATH, SPIKE_THRESHOLD, TRENDING_WINDOW_HOURS
from src.data_ingestion import get_db_connection

logger = logging.getLogger(__name__)


def load_analyzed(conn: sqlite3.Connection) -> pd.DataFrame:
    """Load analyzed article data and add a normalized date column.

    Args:
        conn: Active SQLite connection.

    Returns:
        A dataframe with parsed timestamps and date values.
    """

    try:
        df = pd.read_sql_query("SELECT * FROM analyzed_articles", conn)
    except (pd.errors.DatabaseError, sqlite3.OperationalError) as exc:
        logger.warning("Unable to load analyzed articles: %s", exc)
        return pd.DataFrame()
    if df.empty:
        return df
    df["published_at"] = pd.to_datetime(
        df["published_at"],
        utc=True,
        errors="coerce",
        format="mixed",
    )
    df["date"] = df["published_at"].dt.date
    return df


def compute_topic_frequency_over_time(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate article counts by topic and publication date.

    Args:
        df: Analyzed dataframe.

    Returns:
        Topic frequency dataframe with date, topic, and article_count columns.
    """

    if df.empty:
        return pd.DataFrame(columns=["date", "topic", "article_count"])
    grouped = (
        df.groupby(["date", "dominant_topic_label"])
        .size()
        .reset_index(name="article_count")
        .rename(columns={"dominant_topic_label": "topic"})
    )
    return grouped.sort_values(["date", "topic"]).reset_index(drop=True)


def compute_sentiment_over_time(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate sentiment metrics by publication date.

    Args:
        df: Analyzed dataframe.

    Returns:
        Sentiment trend dataframe.
    """

    if df.empty:
        return pd.DataFrame(
            columns=[
                "date",
                "avg_compound",
                "positive_count",
                "negative_count",
                "neutral_count",
            ]
        )
    sentiment = (
        df.groupby("date")
        .agg(
            avg_compound=("vader_compound", "mean"),
            positive_count=("sentiment_label", lambda values: (values == "positive").sum()),
            negative_count=("sentiment_label", lambda values: (values == "negative").sum()),
            neutral_count=("sentiment_label", lambda values: (values == "neutral").sum()),
        )
        .reset_index()
    )
    return sentiment.sort_values("date").reset_index(drop=True)


def detect_trending_topics(
    df: pd.DataFrame, window_hours: int = 24, spike_threshold: float = 2.0
) -> list[dict[str, float | int | str | bool]]:
    """Compute recent topic spikes compared with historical averages.

    Args:
        df: Analyzed dataframe.
        window_hours: Rolling window size used for recent counts.
        spike_threshold: Minimum spike score treated as trending.

    Returns:
        Sorted topic trend summaries.
    """

    if df.empty:
        return []

    now = datetime.now(UTC)
    window_start = now - timedelta(hours=window_hours)
    results: list[dict[str, float | int | str | bool]] = []

    for topic, topic_df in df.groupby("dominant_topic_label"):
        topic_df = topic_df.copy()
        current_count = int((topic_df["published_at"] >= window_start).sum())
        daily_counts = topic_df.groupby("date").size()
        mean_count = float(daily_counts.mean()) if not daily_counts.empty else 0.0
        std_count = float(daily_counts.std(ddof=0)) if not daily_counts.empty else 0.0
        spike_score = float((current_count - mean_count) / (std_count + 1e-9))
        results.append(
            {
                "topic": topic,
                "current_count": current_count,
                "mean_count": round(mean_count, 3),
                "spike_score": round(spike_score, 3),
                "is_trending": spike_score >= spike_threshold,
            }
        )

    return sorted(results, key=lambda item: item["spike_score"], reverse=True)


def get_top_keywords_global(
    conn: sqlite3.Connection, top_n: int = 20
) -> list[tuple[str, int]]:
    """Return the most common keywords across all preprocessed articles.

    Args:
        conn: Active SQLite connection.
        top_n: Number of keywords to return.

    Returns:
        Ranked keyword counts.
    """

    try:
        df = pd.read_sql_query("SELECT clean_text FROM preprocessed_articles", conn)
    except (pd.errors.DatabaseError, sqlite3.OperationalError) as exc:
        logger.warning("Unable to load preprocessed keywords: %s", exc)
        return []
    if df.empty:
        return []
    counter: Counter[str] = Counter()
    for text in df["clean_text"].fillna(""):
        counter.update(token for token in text.split() if token)
    return counter.most_common(top_n)


def run_trends() -> dict[str, pd.DataFrame | list[dict] | list[tuple[str, int]]]:
    """Run the trend analytics workflow.

    Args:
        None.

    Returns:
        A dictionary containing aggregate trend outputs.
    """

    logger.info("Starting trend analysis.")
    with get_db_connection(DB_PATH) as conn:
        analyzed = load_analyzed(conn)
        topic_freq = compute_topic_frequency_over_time(analyzed)
        sentiment_trend = compute_sentiment_over_time(analyzed)
        trending_topics = detect_trending_topics(
            analyzed,
            window_hours=TRENDING_WINDOW_HOURS,
            spike_threshold=SPIKE_THRESHOLD,
        )
        top_keywords = get_top_keywords_global(conn)
    logger.info("Trend analysis completed.")
    return {
        "topic_freq": topic_freq,
        "sentiment_trend": sentiment_trend,
        "trending_topics": trending_topics,
        "top_keywords": top_keywords,
    }
