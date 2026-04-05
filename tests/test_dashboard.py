"""Tests for dashboard presentation helpers."""

from __future__ import annotations

from src.dashboard import (
    _extract_topic_keywords,
    _resolve_trending_topics,
    _topic_display_label,
    _topic_metric_parts,
)


def test_resolve_trending_topics_prefers_active_spikes() -> None:
    """Active trending topics should drive the count and badge rail."""

    topics = [
        {"topic": "A", "current_count": 3, "spike_score": 2.8, "is_trending": True},
        {"topic": "B", "current_count": 2, "spike_score": 1.2, "is_trending": False},
    ]

    visible_topics, trend_count, has_active_trends = _resolve_trending_topics(topics)

    assert has_active_trends is True
    assert trend_count == 1
    assert [topic["topic"] for topic in visible_topics] == ["A"]


def test_resolve_trending_topics_falls_back_to_watchlist() -> None:
    """When no active spikes exist, show current movers instead of an empty rail."""

    topics = [
        {
            "topic": f"Topic {index}",
            "current_count": 1,
            "spike_score": 1 - (index * 0.1),
            "is_trending": False,
        }
        for index in range(8)
    ]

    visible_topics, trend_count, has_active_trends = _resolve_trending_topics(topics)

    assert has_active_trends is False
    assert trend_count == 6
    assert len(visible_topics) == 6
    assert visible_topics[0]["topic"] == "Topic 0"


def test_topic_display_helpers_shorten_verbose_labels() -> None:
    """Verbose NMF labels should be compressed into readable UI labels."""

    label = (
        "Topic 5: negotiation security policy term foreign foreign policy "
        "border tension military alliance"
    )

    assert _extract_topic_keywords(label) == ["negotiation", "security", "policy"]
    assert _topic_display_label(label) == "Topic 5: negotiation, security, policy"
    assert _topic_metric_parts(label) == (
        "Topic 5",
        "negotiation, security, policy",
    )
