"""Sentiment and topic analysis for preprocessed articles."""

from __future__ import annotations

import logging
import sqlite3
from typing import Any

import numpy as np
import pandas as pd
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import TfidfVectorizer
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from config.settings import (
    DB_PATH,
    NUM_TOPICS,
    SENTIMENT_LABELS,
    TOP_KEYWORDS_PER_TOPIC,
)
from src.data_ingestion import get_db_connection

logger = logging.getLogger(__name__)


def load_preprocessed(conn: sqlite3.Connection) -> pd.DataFrame:
    """Load preprocessed articles from SQLite.

    Args:
        conn: Active SQLite connection.

    Returns:
        A dataframe containing preprocessed article rows.
    """

    try:
        return pd.read_sql_query("SELECT * FROM preprocessed_articles", conn)
    except (pd.errors.DatabaseError, sqlite3.OperationalError) as exc:
        logger.warning("Unable to load preprocessed articles: %s", exc)
        return pd.DataFrame()


def run_sentiment_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """Compute VADER sentiment scores and labels for each article.

    Args:
        df: Preprocessed dataframe containing clean_text.

    Returns:
        Dataframe augmented with VADER sentiment columns and sentiment labels.
    """

    analyzer = SentimentIntensityAnalyzer()
    analyzed = df.copy()
    scores = analyzed["clean_text"].fillna("").map(analyzer.polarity_scores)
    score_df = pd.DataFrame(scores.tolist()).rename(
        columns={
            "neg": "vader_neg",
            "neu": "vader_neu",
            "pos": "vader_pos",
            "compound": "vader_compound",
        }
    )
    analyzed = pd.concat([analyzed.reset_index(drop=True), score_df], axis=1)

    positive_threshold = SENTIMENT_LABELS["positive"]
    negative_threshold = SENTIMENT_LABELS["negative"]

    def label_sentiment(compound_score: float) -> str:
        if compound_score >= positive_threshold:
            return "positive"
        if compound_score <= negative_threshold:
            return "negative"
        return "neutral"

    analyzed["sentiment_label"] = analyzed["vader_compound"].map(label_sentiment)
    return analyzed


def build_tfidf_matrix(texts: list[str]) -> tuple[TfidfVectorizer, Any]:
    """Build a TF-IDF matrix from cleaned text.

    Args:
        texts: Input article texts.

    Returns:
        A tuple of the fitted vectorizer and sparse TF-IDF matrix.
    """

    vectorizer = TfidfVectorizer(
        max_features=5000,
        ngram_range=(1, 2),
        max_df=0.9,
        min_df=2,
    )
    tfidf_matrix = vectorizer.fit_transform(texts)
    return vectorizer, tfidf_matrix


def run_topic_modeling(
    tfidf_matrix: Any, vectorizer: TfidfVectorizer, n_topics: int
) -> tuple[NMF, np.ndarray]:
    """Run NMF topic modeling over a TF-IDF matrix.

    Args:
        tfidf_matrix: Sparse TF-IDF matrix.
        vectorizer: Fitted TF-IDF vectorizer.
        n_topics: Number of requested topics.

    Returns:
        The fitted NMF model and topic membership matrix.
    """

    max_topics = max(
        1,
        min(
            n_topics,
            tfidf_matrix.shape[0],
            tfidf_matrix.shape[1],
            len(vectorizer.get_feature_names_out()),
        ),
    )
    nmf_model = NMF(
        n_components=max_topics,
        random_state=42,
        init="nndsvda",
        max_iter=400,
    )
    topic_matrix = nmf_model.fit_transform(tfidf_matrix)
    return nmf_model, topic_matrix


def get_topic_labels(
    nmf_model: NMF, vectorizer: TfidfVectorizer, n_top_words: int
) -> list[str]:
    """Generate readable topic labels from top-weighted vocabulary terms.

    Args:
        nmf_model: Fitted NMF topic model.
        vectorizer: Fitted TF-IDF vectorizer.
        n_top_words: Number of top words to include in each label.

    Returns:
        Human-readable topic labels.
    """

    feature_names = vectorizer.get_feature_names_out()
    labels: list[str] = []
    for topic_index, topic_weights in enumerate(nmf_model.components_):
        top_indices = topic_weights.argsort()[::-1][:n_top_words]
        top_words = " ".join(feature_names[top_indices])
        labels.append(f"Topic {topic_index + 1}: {top_words}")
    return labels


def assign_topics(
    df: pd.DataFrame, topic_matrix: np.ndarray, topic_labels: list[str]
) -> pd.DataFrame:
    """Assign the dominant topic to each analyzed article.

    Args:
        df: Input dataframe.
        topic_matrix: NMF article-topic weights.
        topic_labels: Human-readable topic labels.

    Returns:
        Dataframe augmented with dominant topic identifiers and labels.
    """

    assigned = df.copy()
    dominant_topic_id = topic_matrix.argmax(axis=1)
    assigned["dominant_topic_id"] = dominant_topic_id
    assigned["dominant_topic_label"] = [
        topic_labels[index] for index in dominant_topic_id
    ]
    return assigned


def save_analysis_results(df: pd.DataFrame, conn: sqlite3.Connection) -> None:
    """Persist analyzed article data into SQLite.

    Args:
        df: Analyzed dataframe.
        conn: Active SQLite connection.

    Returns:
        None.
    """

    with conn:
        df.to_sql("analyzed_articles", conn, if_exists="replace", index=False)


def run_analysis() -> None:
    """Run the full analysis pipeline from SQLite input to SQLite output.

    Args:
        None.

    Returns:
        None.
    """

    logger.info("Starting analysis pipeline.")
    with get_db_connection(DB_PATH) as conn:
        df = load_preprocessed(conn)
        if df.empty:
            logger.warning("No preprocessed data available for analysis.")
            save_analysis_results(df, conn)
            return
        analyzed = run_sentiment_analysis(df)
        vectorizer, tfidf_matrix = build_tfidf_matrix(
            analyzed["clean_text"].fillna("").tolist()
        )
        if tfidf_matrix.shape[1] == 0:
            logger.warning("TF-IDF matrix is empty. Skipping topic modeling.")
            analyzed["dominant_topic_id"] = 0
            analyzed["dominant_topic_label"] = "Topic 1: unavailable"
        else:
            nmf_model, topic_matrix = run_topic_modeling(
                tfidf_matrix=tfidf_matrix,
                vectorizer=vectorizer,
                n_topics=NUM_TOPICS,
            )
            topic_labels = get_topic_labels(
                nmf_model=nmf_model,
                vectorizer=vectorizer,
                n_top_words=TOP_KEYWORDS_PER_TOPIC,
            )
            analyzed = assign_topics(analyzed, topic_matrix, topic_labels)
        save_analysis_results(analyzed, conn)
    logger.info("Analysis pipeline completed.")
