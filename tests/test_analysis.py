"""Tests for analysis utilities."""

from __future__ import annotations

import pandas as pd

from src.analysis import build_tfidf_matrix, run_sentiment_analysis


def test_run_sentiment_analysis_adds_expected_columns() -> None:
    """Validate sentiment analysis output columns.

    Args:
        None.

    Returns:
        None.
    """

    df = pd.DataFrame(
        {
            "clean_text": [
                "market momentum remains strong and investor optimism is rising",
                "cyber attack caused severe disruption and costly downtime",
            ]
        }
    )
    analyzed = run_sentiment_analysis(df)
    expected = {
        "vader_neg",
        "vader_neu",
        "vader_pos",
        "vader_compound",
        "sentiment_label",
    }
    assert expected <= set(analyzed.columns)


def test_sentiment_labels_are_constrained() -> None:
    """Validate sentiment labels stay within the allowed vocabulary.

    Args:
        None.

    Returns:
        None.
    """

    df = pd.DataFrame({"clean_text": ["good excellent progress", "bad severe decline"]})
    analyzed = run_sentiment_analysis(df)
    assert set(analyzed["sentiment_label"]).issubset({"positive", "negative", "neutral"})


def test_build_tfidf_matrix_returns_sparse_matrix_with_expected_shape() -> None:
    """Validate TF-IDF matrix creation shape.

    Args:
        None.

    Returns:
        None.
    """

    texts = [
        "ai model improves prediction accuracy for research teams",
        "ai model supports automation in research labs worldwide",
        "climate policy pushes renewable energy investment forward",
    ]
    _, matrix = build_tfidf_matrix(texts)
    assert matrix.shape[0] == len(texts)
    assert matrix.shape[1] > 0
