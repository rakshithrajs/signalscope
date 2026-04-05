# SignalScope: Run Guide and Internal Design

## What SignalScope Is

SignalScope is a local news intelligence pipeline. It takes news articles, cleans the text, computes sentiment, extracts latent topics, measures topic movement over time, and presents the results in a Dash dashboard.

The project supports two ingestion modes:

- Mock mode: generates deterministic sample articles across seven realistic domains
- Live mode: fetches articles from NewsAPI or NewsData.io if you provide a valid API key

All stages persist their outputs into a SQLite database so each processing step can be inspected independently.

## Project Flow

```text
Raw Articles
  -> articles table
  -> preprocessing
  -> preprocessed_articles table
  -> sentiment + topic analysis
  -> analyzed_articles table
  -> trend aggregation
  -> dashboard
```

## Directory Overview

- `config/settings.py`: shared configuration, filesystem paths, and logging
- `src/data_ingestion.py`: article generation, NewsAPI fetches, SQLite writes
- `src/preprocessing.py`: deduplication, text cleaning, tokenization, lemmatization
- `src/analysis.py`: VADER sentiment scoring and NMF topic modeling
- `src/trends.py`: topic frequency, sentiment trend aggregates, spike detection
- `src/dashboard.py`: Plotly Dash dashboard
- `main.py`: CLI entrypoint that orchestrates the full pipeline
- `tests/`: unit tests for ingestion, preprocessing, and analysis
- `data/news.db`: SQLite database created when the pipeline runs
- `logs/signalscope.log`: runtime logs

## How To Run It

### 1. Open the project directory

```powershell
cd D:\Projects\SignalScope\signalscope
```

### 2. Install dependencies if needed

If the environment is already set up, you can skip this. Otherwise:

```powershell
uv sync
uv run python -m nltk.downloader stopwords wordnet punkt averaged_perceptron_tagger
```

### 3. Run the pipeline with mock data

```powershell
uv run python main.py --mock
```

This does not start the web app. It only builds the data pipeline outputs.

### 4. Run the pipeline and launch the dashboard

```powershell
uv run python main.py --mock --dashboard
```

Then open:

```text
http://127.0.0.1:8050
```

### 5. Run only the dashboard against existing data

If the database already exists:

```powershell
uv run python src/dashboard.py
```

### 5b. Run against live API data

```powershell
uv run python main.py --live --dashboard
```

### 6. Run tests

```powershell
uv run pytest tests/ -v --tb=short
```

## What You Should See

### Terminal Output

When you run:

```powershell
uv run python main.py --mock
```

you should see log messages similar to:

- ingestion started
- 200 deterministic mock articles generated
- 200 new articles inserted into SQLite
- preprocessing completed
- analysis pipeline completed
- trend analysis completed

That means the end-to-end pipeline worked.

### Files Created

After a successful run, you should have:

- `data/news.db`
- `logs/signalscope.log`

The database contains:

- `articles`
- `preprocessed_articles`
- `analyzed_articles`

### Dashboard Results

When you open the dashboard in the browser, you should see:

- Header: `SignalScope`
- Subtitle: `AI-Powered News Intelligence Dashboard`
- Four metric cards:
  - total articles analyzed
  - trending topics count
  - average sentiment score
  - most dominant topic
- A `Trending Now` section with badges
- A topic-frequency line chart with a multi-select filter
- A sentiment trend chart with a line and bars
- A top-keywords bar chart
- A latest-articles table

In mock mode, the charts should be populated immediately because the generator creates 150 articles across seven distinct domains.

## Internal Processing Stages

## 1. Configuration

File: `config/settings.py`

This module centralizes:

- database path
- log path
- trend thresholds
- topic count
- sentiment thresholds

It also initializes logging once so every module can use standard log output.

## 2. Ingestion

File: `src/data_ingestion.py`

Main responsibilities:

- create the SQLite connection
- create the `articles` table
- fetch from NewsAPI when configured
- generate deterministic mock data when in mock mode
- persist raw article records

### Mock Articles

The generator creates content across seven domains:

- artificial intelligence
- climate change
- global economy
- public health
- geopolitics
- cybersecurity
- space exploration

Each article includes:

- `title`
- `description`
- `source`
- `publishedAt`
- `url`

The descriptions are deliberately long and coherent so topic modeling and sentiment analysis have enough signal to work with.

## 3. Preprocessing

File: `src/preprocessing.py`

This stage:

- loads the `articles` table into pandas
- removes rows that are empty in both title and description
- removes duplicate URLs
- merges title and description into `full_text`
- normalizes text into `clean_text`
- computes `word_count`
- removes rows with fewer than 5 cleaned tokens
- writes the result to `preprocessed_articles`

### Text Cleaning Details

`clean_text()` performs:

- lowercase conversion
- URL removal
- HTML tag removal
- punctuation and digit removal
- tokenization with NLTK
- stopword removal
- lemmatization with WordNet

This stage is important because both sentiment and topic extraction depend on stable normalized text.

## 4. Analysis

File: `src/analysis.py`

This stage reads `preprocessed_articles` and adds two kinds of intelligence:

### Sentiment

Using VADER, each article gets:

- `vader_neg`
- `vader_neu`
- `vader_pos`
- `vader_compound`
- `sentiment_label`

The label is assigned as:

- `positive` if compound >= 0.05
- `negative` if compound <= -0.05
- `neutral` otherwise

### Topic Modeling

Topic extraction uses:

- `TfidfVectorizer`
- `NMF`

Flow:

1. Convert cleaned text into TF-IDF features
2. Fit an NMF model with up to seven topics
3. Extract top keywords per topic
4. Assign each article a dominant topic ID
5. Assign each article a readable dominant topic label

The enriched rows are written to `analyzed_articles`.

## 5. Trend Detection

File: `src/trends.py`

This stage derives aggregate intelligence from `analyzed_articles`.

### Topic Frequency Over Time

It groups articles by:

- date
- dominant topic label

and computes article counts.

### Sentiment Over Time

It groups by date and computes:

- average compound sentiment
- positive count
- negative count
- neutral count

### Trending Topics

For each topic, SignalScope computes:

- recent article count in the configured window
- historical mean daily count
- historical standard deviation
- spike score

Formula:

```text
spike_score = (current_count - mean_count) / (std_count + 1e-9)
```

A topic is marked trending if the spike score is greater than or equal to the configured threshold.

### Top Keywords

It also counts the most common tokens globally across `preprocessed_articles`.

## 6. Dashboard

File: `src/dashboard.py`

The dashboard loads data directly from SQLite at startup. It does not require manually passing intermediate files or in-memory objects.

The layout includes:

- title and subtitle
- summary metric cards
- trending badges
- topic frequency chart
- sentiment chart
- keyword chart
- article table

The topic-frequency chart is interactive through a Dash callback bound to the multi-select dropdown.

## Typical Execution Sequence

When you run:

```powershell
uv run python main.py --mock --dashboard
```

the order is:

1. `run_ingestion()`
2. `load_articles()`
3. `preprocess_pipeline()`
4. `save_preprocessed()`
5. `run_analysis()`
6. `run_trends()`
7. `create_app()`
8. Dash server starts on port `8050`

## How To Inspect The Data

### Check the SQLite file exists

```powershell
Get-Item .\data\news.db
```

### Check the log file exists

```powershell
Get-Item .\logs\signalscope.log
```

### Inspect article counts with Python

```powershell
uv run python -c "import sqlite3; conn=sqlite3.connect('data/news.db'); print(conn.execute('select count(*) from articles').fetchone()[0]); print(conn.execute('select count(*) from preprocessed_articles').fetchone()[0]); print(conn.execute('select count(*) from analyzed_articles').fetchone()[0])"
```

Expected in mock mode:

- `articles`: about 200
- `preprocessed_articles`: about 200
- `analyzed_articles`: about 200

## Common Run Modes

### Full local demo

```powershell
uv run python main.py --mock --dashboard
```

Use this first.

### Refresh pipeline without launching the dashboard

```powershell
uv run python main.py --mock
```

### Launch dashboard from existing processed data

```powershell
uv run python src/dashboard.py
```

### Use a real NewsAPI key

PowerShell:

```powershell
$env:NEWS_API_KEY="your_key_here"
uv run python main.py --live --dashboard
```

### Use a NewsData.io key

PowerShell:

```powershell
$env:NEWSDATA_API_KEY="your_key_here"
uv run python main.py --live --dashboard
```

## What Success Looks Like

You are done when all of the following are true:

- tests pass
- `data/news.db` exists
- the three SQLite tables exist
- the terminal logs show ingestion, preprocessing, analysis, and trend completion
- `http://127.0.0.1:8050` opens and shows populated dashboard sections

## Important Notes

- The first recommended run is mock mode because it is deterministic and does not depend on network/API availability.
- The dashboard process is expected to keep running until you stop it manually.
- If a dashboard command appears to "hang", that usually means the web server is running correctly.
- To stop the server in the terminal, press `Ctrl+C`.
