![Python](https://img.shields.io/badge/python-3.11-blue)
![uv](https://img.shields.io/badge/uv-managed-green)
![License](https://img.shields.io/badge/license-MIT-brightgreen)

# SignalScope

AI-driven news intelligence and trend detection engine for extracting sentiment, topics, and emerging spikes from news flows.

## Problem Statement

Modern news cycles move faster than manual review can handle, which makes it hard to spot topic acceleration, sentiment shifts, and weak signals early. Analysts often work across fragmented dashboards that do not connect ingestion, text cleaning, topic extraction, and trend scoring in one repeatable pipeline. SignalScope addresses that gap with a local SQLite-backed workflow that can run from live NewsAPI results or deterministic mock data. The project turns raw articles into interpretable topics, sentiment trends, and a ready-to-run dashboard for rapid investigation.

## Features

- 📰 Ingests up to 200 articles from NewsAPI, NewsData.io, or deterministic mock data
- 🌐 Supports live ingestion via `NEWS_API_KEY` or `NEWSDATA_API_KEY`
- 🧹 Cleans and normalizes article text with NLTK preprocessing
- 😊 Scores sentiment with VADER and labels each article
- 🧠 Detects latent themes with TF-IDF and NMF topic modeling
- 📈 Computes topic frequency, sentiment trends, and spike detection
- 🎛️ Serves an interactive Plotly Dash dashboard backed by SQLite

## Architecture

```text
[NewsAPI / Mock Data]
       |
       v
[data_ingestion.py] --> [SQLite: articles]
       |
       v
[preprocessing.py] --> [SQLite: preprocessed_articles]
       |
       v
[analysis.py] --> [SQLite: analyzed_articles]
       |
       v
[trends.py] --> trend signals + spike detection
       |
       v
[dashboard.py] --> Plotly Dash (port 8050)
```

## Tech Stack

| Library | Purpose | Managed by |
| --- | --- | --- |
| Python 3.11 | Runtime | uv |
| pandas | Tabular processing | uv |
| numpy | Numerical utilities | uv |
| scikit-learn | TF-IDF and NMF topic modeling | uv |
| nltk | Tokenization, stopwords, lemmatization | uv |
| vaderSentiment | Sentiment scoring | uv |
| plotly | Visualizations | uv |
| dash | Interactive dashboard framework | uv |
| dash-bootstrap-components | Bootstrap layout/theme components | uv |
| requests | NewsAPI ingestion | uv |
| scipy | Scientific computation support | uv |
| pytest / pytest-cov | Test suite and coverage | uv |

## Quickstart

```bash
git clone <your-repo-url>
cd signalscope
uv sync
uv run python -m nltk.downloader stopwords wordnet punkt
uv run python main.py --mock --dashboard
```

## CLI Usage

```bash
uv run python main.py --mock
uv run python main.py --mock --dashboard
uv run python main.py --live --dashboard
uv run python main.py --skip-ingest --skip-preprocess --dashboard
uv run python main.py --api-key YOUR_NEWSAPI_KEY
uv run python main.py --live --lookback-days 90 --reset-db --dashboard
uv run python src/dashboard.py
```

You can also use NewsData.io by setting `NEWSDATA_API_KEY` in your shell and then running:

```bash
uv run python main.py --live --dashboard
uv run python main.py --live --lookback-days 90 --reset-db --dashboard
```

## Screenshots
 
 ![Dashboard screenshot placeholder](pics/dashboard_screenshot.png)
 Dashboard overview
![Trending topic panel placeholder](pics/trending_topics.png)
 Trending topics panel
![Topic frequency and sentiment charts placeholder](pics/topic_frequency_setiment.png)
 Topic frequency and sentiment charts

## Future Improvements

- Add scheduled incremental ingestion and retention policies
- Introduce richer entity extraction and source clustering
- Support article deduplication by semantic similarity, not only URL
- Add alert delivery for spike detections via email or chat
- Expand evaluation with topic coherence and drift monitoring

## License

MIT License. See the repository license file for distribution terms.
