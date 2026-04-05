"""Text preprocessing pipeline for news article analysis."""

from __future__ import annotations

import logging
import re
import sqlite3

import pandas as pd
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk.tokenize import word_tokenize

logger = logging.getLogger(__name__)

_STOP_WORDS = set(stopwords.words("english"))
_LEMMATIZER = WordNetLemmatizer()


def load_articles(conn: sqlite3.Connection) -> pd.DataFrame:
    """Load raw articles from SQLite into a dataframe.

    Args:
        conn: Active SQLite connection.

    Returns:
        A dataframe of article records.
    """

    try:
        return pd.read_sql_query("SELECT * FROM articles", conn)
    except (pd.errors.DatabaseError, sqlite3.OperationalError) as exc:
        logger.warning("Unable to load articles table: %s", exc)
        return pd.DataFrame()


def drop_duplicates_and_nulls(df: pd.DataFrame) -> pd.DataFrame:
    """Drop empty article rows and duplicate URLs.

    Args:
        df: Raw article dataframe.

    Returns:
        A cleaned dataframe with duplicates and null-only rows removed.
    """

    cleaned = df.dropna(subset=["title", "description"], how="all")
    if "url" in cleaned.columns:
        cleaned = cleaned.drop_duplicates(subset=["url"])
    return cleaned.reset_index(drop=True)


def combine_text(df: pd.DataFrame) -> pd.DataFrame:
    """Combine title and description into a single text field.

    Args:
        df: Input dataframe.

    Returns:
        Dataframe with an added full_text column.
    """

    combined = df.copy()
    combined["full_text"] = combined["title"].fillna("") + " " + combined[
        "description"
    ].fillna("")
    return combined


def clean_text(text: str) -> str:
    """Normalize article text for downstream NLP tasks.

    Args:
        text: Raw text to normalize.

    Returns:
        A lowercase, lemmatized string with stopwords and noise removed.
    """

    normalized = text.lower()
    normalized = re.sub(r"https?://\S+|www\.\S+", " ", normalized)
    normalized = re.sub(r"<[^>]+>", " ", normalized)
    normalized = re.sub(r"[^a-z\s]", " ", normalized)
    tokens = word_tokenize(normalized, preserve_line=True)
    filtered_tokens = [
        _LEMMATIZER.lemmatize(token)
        for token in tokens
        if token.isalpha() and token not in _STOP_WORDS
    ]
    return " ".join(filtered_tokens).strip()


def preprocess_pipeline(df: pd.DataFrame) -> pd.DataFrame:
    """Run the complete preprocessing pipeline on article data.

    Args:
        df: Raw article dataframe.

    Returns:
        A preprocessed dataframe filtered for useful NLP content.
    """

    before_rows = len(df)
    processed = drop_duplicates_and_nulls(df)
    processed = combine_text(processed)
    processed["clean_text"] = processed["full_text"].fillna("").map(clean_text)
    processed["word_count"] = processed["clean_text"].str.split().map(len)
    processed = processed.loc[processed["word_count"] >= 5].reset_index(drop=True)
    logger.info(
        "Preprocessing completed. rows_before=%s rows_after=%s rows_dropped=%s",
        before_rows,
        len(processed),
        before_rows - len(processed),
    )
    return processed


def save_preprocessed(df: pd.DataFrame, conn: sqlite3.Connection) -> None:
    """Persist preprocessed data into SQLite.

    Args:
        df: Preprocessed dataframe.
        conn: Active SQLite connection.

    Returns:
        None.
    """

    with conn:
        df.to_sql("preprocessed_articles", conn, if_exists="replace", index=False)
