"""Command-line entry point for the SignalScope pipeline."""

from __future__ import annotations

import argparse

from config.settings import DB_PATH, logger
from src.analysis import run_analysis
from src.data_ingestion import get_db_connection, reset_database, run_ingestion
from src.preprocessing import load_articles, preprocess_pipeline, save_preprocessed
from src.trends import run_trends


def main() -> None:
    """Run the SignalScope pipeline and optionally launch the dashboard.

    Args:
        None.

    Returns:
        None.
    """

    parser = argparse.ArgumentParser(
        description="SignalScope - AI News Intelligence Pipeline"
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Use mock data",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Use live API data instead of mock data",
    )
    parser.add_argument("--api-key", type=str, help="NewsAPI key (overrides env var)")
    parser.add_argument(
        "--lookback-days",
        type=int,
        default=0,
        help="Request live articles published within the last N days.",
    )
    parser.add_argument("--skip-ingest", action="store_true")
    parser.add_argument("--skip-preprocess", action="store_true")
    parser.add_argument("--skip-analysis", action="store_true")
    parser.add_argument(
        "--reset-db",
        action="store_true",
        help="Delete the existing SQLite database before running",
    )
    parser.add_argument(
        "--dashboard",
        action="store_true",
        help="Launch Dash dashboard after pipeline",
    )
    parser.add_argument("--port", type=int, default=8050)
    args = parser.parse_args()

    use_mock = args.mock or not args.live

    if args.reset_db:
        reset_database(DB_PATH)

    if not args.skip_ingest:
        run_ingestion(
            use_mock=use_mock,
            api_key_override=args.api_key,
            lookback_days=args.lookback_days or None,
        )

    with get_db_connection(DB_PATH) as conn:
        if not args.skip_preprocess:
            df = load_articles(conn)
            df = preprocess_pipeline(df)
            save_preprocessed(df, conn)

    if not args.skip_analysis:
        run_analysis()

    trend_data = run_trends()
    active_trend_count = sum(
        1 for topic in trend_data["trending_topics"] if topic.get("is_trending")
    )
    logger.info(
        "Trend computation completed with %s trending topics.",
        active_trend_count,
    )

    if args.dashboard:
        from src.dashboard import create_app

        app = create_app()
        app.run(debug=False, port=args.port)


if __name__ == "__main__":
    main()
