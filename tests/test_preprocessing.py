"""Tests for preprocessing utilities."""

from __future__ import annotations

import pandas as pd

from src.preprocessing import clean_text, preprocess_pipeline


def test_clean_text_removes_url_digits_and_punctuation() -> None:
    """Validate text normalization removes noisy tokens.

    Args:
        None.

    Returns:
        None.
    """

    cleaned = clean_text("Visit https://example.com today!!! 123")
    assert "https" not in cleaned
    assert "123" not in cleaned
    assert "!" not in cleaned


def test_clean_text_output_is_lowercase() -> None:
    """Validate clean_text lowercases its output.

    Args:
        None.

    Returns:
        None.
    """

    cleaned = clean_text("MIXED Case INPUT")
    assert cleaned == cleaned.lower()


def test_clean_text_removes_common_stopwords() -> None:
    """Validate stopword removal from normalized text.

    Args:
        None.

    Returns:
        None.
    """

    cleaned = clean_text("The system is stable and the signal is clear")
    tokens = cleaned.split()
    assert "the" not in tokens
    assert "is" not in tokens
    assert "and" not in tokens


def test_preprocess_pipeline_drops_short_rows() -> None:
    """Validate the preprocessing pipeline removes short articles.

    Args:
        None.

    Returns:
        None.
    """

    df = pd.DataFrame(
        [
            {"title": "Tiny", "description": "small", "url": "https://a.test"},
            {
                "title": "Important market signal",
                "description": "This article contains enough meaningful language for robust downstream analysis today.",
                "url": "https://b.test",
            },
        ]
    )
    processed = preprocess_pipeline(df)
    assert len(processed) == 1
    assert processed.iloc[0]["url"] == "https://b.test"
