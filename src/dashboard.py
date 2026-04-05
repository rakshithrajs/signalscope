"""Plotly Dash application for SignalScope analytics."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import dash
import dash_bootstrap_components as dbc
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, State, dash_table, dcc, html
from plotly.subplots import make_subplots

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import DB_PATH
from src.data_ingestion import get_db_connection
from src.trends import run_trends

logger = logging.getLogger(__name__)

ACCENT = "#e60023"
ACCENT_SOFT = "#ffccd5"
SECONDARY_ACCENT = "#2dd4bf"
WARM_ACCENT = "#f59e0b"
BORDER = "rgba(255, 255, 255, 0.08)"
SURFACE = "#171a20"
SURFACE_ALT = "#1f2430"
PAGE_BG = "#0d1016"
TEXT = "#f3f4f6"
MUTED = "#98a2b3"
GRID = "rgba(255, 255, 255, 0.08)"

PLOT_LAYOUT = {
    "template": "plotly_dark",
    "paper_bgcolor": "rgba(0,0,0,0)",
    "plot_bgcolor": "rgba(0,0,0,0)",
    "font": {"color": TEXT, "family": "Avenir Next, Segoe UI, sans-serif"},
    "margin": {"l": 20, "r": 20, "t": 36, "b": 20},
    "xaxis": {"gridcolor": GRID, "zerolinecolor": GRID},
    "yaxis": {"gridcolor": GRID, "zerolinecolor": GRID},
    "legend": {
        "orientation": "h",
        "yanchor": "bottom",
        "y": 1.02,
        "xanchor": "right",
        "x": 1,
    },
}


def _extract_topic_keywords(topic_label: str, max_keywords: int = 3) -> list[str]:
    """Extract a compact ordered keyword list from a verbose topic label."""

    if ":" not in topic_label:
        return []
    keyword_text = topic_label.split(":", maxsplit=1)[1]
    keywords: list[str] = []
    seen: set[str] = set()
    for keyword in keyword_text.split():
        normalized = keyword.strip().lower()
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        keywords.append(normalized)
        if len(keywords) >= max_keywords:
            break
    return keywords


def _topic_display_label(topic_label: str, max_keywords: int = 3) -> str:
    """Render a readable short-form topic label for charts and controls."""

    topic_prefix = topic_label.split(":", maxsplit=1)[0].strip()
    keywords = _extract_topic_keywords(topic_label, max_keywords=max_keywords)
    if not keywords:
        return topic_prefix or topic_label
    return f"{topic_prefix}: {', '.join(keywords)}"


def _topic_metric_parts(topic_label: str) -> tuple[str, str | None]:
    """Split a topic label into a short metric value and supporting caption."""

    topic_prefix = topic_label.split(":", maxsplit=1)[0].strip() or topic_label
    keywords = _extract_topic_keywords(topic_label)
    caption = ", ".join(keywords) if keywords else None
    return topic_prefix, caption


def _resolve_trending_topics(
    trending_topics: list[dict],
    max_watchlist_items: int = 6,
) -> tuple[list[dict], int, bool]:
    """Resolve which topics to show in the badge rail.

    Args:
        trending_topics: Topic summaries produced by trend analysis.
        max_watchlist_items: Maximum non-trending items shown as a fallback.

    Returns:
        The topics to render, the metric count to show, and whether the list is active.
    """

    active_topics = [
        item
        for item in trending_topics
        if item.get("is_trending") and item.get("current_count", 0) > 0
    ]
    if active_topics:
        return active_topics, len(active_topics), True

    watchlist = [
        item for item in trending_topics if item.get("current_count", 0) > 0
    ][:max_watchlist_items]
    return watchlist, len(watchlist), False


def _load_dashboard_data() -> tuple[pd.DataFrame, dict]:
    """Load article and trend data for the dashboard startup snapshot.

    Args:
        None.

    Returns:
        The analyzed articles dataframe and computed trend dictionary.
    """

    try:
        with get_db_connection(DB_PATH) as conn:
            analyzed = pd.read_sql_query(
                """
                SELECT title, source, published_at, sentiment_label,
                       dominant_topic_label, vader_compound
                FROM analyzed_articles
                ORDER BY published_at DESC
                """,
                conn,
            )
    except Exception as exc:
        logger.warning("Unable to load dashboard article table: %s", exc)
        analyzed = pd.DataFrame(
            columns=[
                "title",
                "source",
                "published_at",
                "sentiment_label",
                "dominant_topic_label",
                "vader_compound",
            ]
        )
    return analyzed, run_trends()


def _serialize_dashboard_data() -> dict:
    """Load and serialize dashboard datasets from SQLite.

    Args:
        None.

    Returns:
        A JSON-serializable dashboard payload.
    """

    analyzed_df, trend_data = _load_dashboard_data()
    return {
        "analyzed": analyzed_df.to_dict("records"),
        "topic_freq": trend_data["topic_freq"].to_dict("records"),
        "sentiment_trend": trend_data["sentiment_trend"].to_dict("records"),
        "trending_topics": trend_data["trending_topics"],
        "top_keywords": [
            {"keyword": keyword, "count": count}
            for keyword, count in trend_data["top_keywords"]
        ],
    }


def _build_metric_card(title: str, value: str, subtitle: str | None = None) -> dbc.Card:
    """Create a metric card component for the dashboard header row.

    Args:
        title: Card title.
        value: Primary card metric value.

    Returns:
        A configured Dash Bootstrap card.
    """

    return dbc.Card(
        dbc.CardBody(
            [
                html.Div(
                    title,
                    style={
                        "textTransform": "uppercase",
                        "fontSize": "0.72rem",
                        "letterSpacing": "0.12em",
                        "color": MUTED,
                        "fontWeight": "600",
                    },
                ),
                html.H3(
                    value,
                    className="mt-2 mb-0",
                    style={
                        "fontWeight": "800",
                        "color": TEXT,
                        "fontSize": "clamp(1.8rem, 3vw, 2.5rem)",
                    },
                ),
                html.Div(
                    subtitle or "",
                    style={
                        "minHeight": "1.25rem",
                        "marginTop": "0.45rem",
                        "fontSize": "0.88rem",
                        "color": MUTED,
                        "whiteSpace": "nowrap",
                        "overflow": "hidden",
                        "textOverflow": "ellipsis",
                    },
                ),
            ]
        ),
        className="h-100 border-0",
        style={
            "background": f"linear-gradient(180deg, {SURFACE_ALT} 0%, {SURFACE} 100%)",
            "border": f"1px solid {BORDER}",
            "borderRadius": "22px",
            "boxShadow": "0 24px 60px rgba(0, 0, 0, 0.28)",
        },
    )


def _build_section_card(title: str, description: str, content: list) -> dbc.Card:
    """Create a consistent section wrapper card."""

    return dbc.Card(
        dbc.CardBody(
            [
                html.Div(
                    [
                        html.Div(
                            title,
                            style={
                                "fontSize": "1.05rem",
                                "fontWeight": "700",
                                "color": TEXT,
                            },
                        ),
                        html.Div(
                            description,
                            style={
                                "fontSize": "0.92rem",
                                "color": MUTED,
                                "marginTop": "0.2rem",
                            },
                        ),
                    ],
                    className="mb-3",
                ),
                *content,
            ]
        ),
        className="border-0 mb-4",
        style={
            "background": f"linear-gradient(180deg, {SURFACE_ALT} 0%, {SURFACE} 100%)",
            "border": f"1px solid {BORDER}",
            "borderRadius": "28px",
            "boxShadow": "0 26px 70px rgba(0, 0, 0, 0.28)",
        },
    )


def _build_sentiment_figure(sentiment_df: pd.DataFrame) -> go.Figure:
    """Create the sentiment trend figure with dual y-axes.

    Args:
        sentiment_df: Sentiment aggregate dataframe.

    Returns:
        A plotly figure object.
    """

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    if not sentiment_df.empty:
        fig.add_trace(
            go.Scatter(
                x=sentiment_df["date"],
                y=sentiment_df["avg_compound"],
                name="Avg Compound",
                mode="lines+markers",
                line={"color": SECONDARY_ACCENT, "width": 3},
                marker={"size": 7},
            ),
            secondary_y=False,
        )
        fig.add_trace(
            go.Bar(
                x=sentiment_df["date"],
                y=sentiment_df["positive_count"],
                name="Positive Count",
                marker_color=SECONDARY_ACCENT,
                opacity=0.82,
            ),
            secondary_y=True,
        )
        fig.add_trace(
            go.Bar(
                x=sentiment_df["date"],
                y=sentiment_df["negative_count"],
                name="Negative Count",
                marker_color=ACCENT,
                opacity=0.78,
            ),
            secondary_y=True,
        )
    fig.update_layout(**PLOT_LAYOUT, barmode="group")
    fig.update_yaxes(title_text="Compound Score", secondary_y=False)
    fig.update_yaxes(title_text="Article Counts", secondary_y=True)
    return fig


def _build_topic_figure(topic_freq_df: pd.DataFrame, selected_topics: list[str]) -> go.Figure:
    """Create the topic-frequency line chart.

    Args:
        topic_freq_df: Topic frequency dataframe.
        selected_topics: Selected topics to display.

    Returns:
        A plotly figure object.
    """

    if topic_freq_df.empty:
        fig = px.line(
            pd.DataFrame({"date": [], "article_count": [], "topic": []}),
            x="date",
            y="article_count",
            color="topic",
            template="plotly_dark",
        )
        fig.update_layout(**PLOT_LAYOUT)
        return fig

    filtered = (
        topic_freq_df[topic_freq_df["topic"].isin(selected_topics)]
        if selected_topics
        else topic_freq_df
    )
    fig = px.line(
        filtered,
        x="date",
        y="article_count",
        color="topic",
        template="plotly_dark",
        markers=True,
        color_discrete_sequence=[
            ACCENT,
            SECONDARY_ACCENT,
            WARM_ACCENT,
            "#60a5fa",
            "#a78bfa",
            "#f472b6",
        ],
    )
    fig.update_layout(**PLOT_LAYOUT)
    fig.update_traces(line={"width": 3}, marker={"size": 7})
    return fig


def _build_keyword_figure(keyword_df: pd.DataFrame) -> go.Figure:
    """Create the global keyword bar chart.

    Args:
        keyword_df: Keyword count dataframe.

    Returns:
        A plotly figure object.
    """

    if keyword_df.empty:
        keyword_df = pd.DataFrame({"keyword": [], "count": []})
    fig = px.bar(
        keyword_df.sort_values("count", ascending=True),
        x="count",
        y="keyword",
        orientation="h",
        template="plotly_dark",
        color="count",
        color_continuous_scale=["#334155", ACCENT],
    )
    fig.update_layout(**PLOT_LAYOUT, coloraxis_showscale=False)
    return fig


def create_app() -> dash.Dash:
    """Create and configure the standalone Dash application.

    Args:
        None.

    Returns:
        A configured Dash app instance.
    """

    app = dash.Dash(
        __name__,
        external_stylesheets=[dbc.themes.BOOTSTRAP],
        assets_folder=str(PROJECT_ROOT / "assets"),
    )
    app.title = "SignalScope"

    app.layout = dbc.Container(
        [
            html.Div(
                [
                    dbc.Row(
                        [
                            dbc.Col(
                                [
                                    html.Div(
                                        "AI NEWS INTELLIGENCE",
                                        style={
                                            "fontSize": "0.78rem",
                                            "fontWeight": "700",
                                            "letterSpacing": "0.16em",
                                            "color": ACCENT_SOFT,
                                        },
                                    ),
                                    html.H1(
                                        "SignalScope",
                                        className="fw-bold mb-2",
                                        style={
                                            "fontSize": "clamp(2.4rem, 5vw, 4.25rem)",
                                            "lineHeight": "0.95",
                                            "color": TEXT,
                                            "fontFamily": "Georgia, Times New Roman, serif",
                                        },
                                    ),
                                    html.P(
                                        "A darker command center for topic momentum, sentiment shifts, and the latest article signals.",
                                        className="mb-0",
                                        style={
                                            "maxWidth": "640px",
                                            "fontSize": "1rem",
                                            "color": MUTED,
                                        },
                                    ),
                                ],
                                lg=8,
                            ),
                            dbc.Col(
                                html.Div(
                                    [
                                        html.Div(
                                            "Live dashboard",
                                            style={
                                                "fontSize": "0.9rem",
                                                "color": MUTED,
                                                "marginBottom": "0.35rem",
                                            },
                                        ),
                                        html.Div(
                                            "Auto-refreshes every 30 seconds",
                                            style={
                                                "fontWeight": "600",
                                                "color": TEXT,
                                            },
                                        ),
                                    ],
                                    style={
                                        "background": "rgba(22, 26, 32, 0.88)",
                                        "backdropFilter": "blur(14px)",
                                        "border": f"1px solid {BORDER}",
                                        "borderRadius": "22px",
                                        "padding": "1rem 1.15rem",
                                        "boxShadow": "0 18px 40px rgba(0, 0, 0, 0.25)",
                                    },
                                ),
                                lg=4,
                                className="mt-4 mt-lg-0",
                            ),
                        ],
                    ),
                ],
                style={
                    "padding": "3rem 0 2rem 0",
                },
            ),
            dbc.Row(
                [
                    dbc.Col(html.Div(id="metric-total"), md=3),
                    dbc.Col(html.Div(id="metric-trending"), md=3),
                    dbc.Col(html.Div(id="metric-sentiment"), md=3),
                    dbc.Col(html.Div(id="metric-topic"), md=3),
                ],
                className="g-3 mb-4",
            ),
            _build_section_card(
                "Trending Now",
                "Topics with the strongest recent movement.",
                [
                    html.Div(id="trending-badges"),
                ],
            ),
            _build_section_card(
                "Topic Frequency",
                "Track how coverage volume changes over time by topic.",
                [
                    dcc.Dropdown(
                        id="topic-filter",
                        options=[],
                        value=[],
                        multi=True,
                        placeholder="Filter topics",
                        className="dashboard-dropdown mb-3",
                    ),
                    dcc.Graph(
                        id="topic-frequency-chart",
                        config={"displayModeBar": False},
                    ),
                ],
            ),
            _build_section_card(
                "Sentiment Trend",
                "Average sentiment and positive versus negative article counts.",
                [
                    dcc.Graph(
                        id="sentiment-chart",
                        config={"displayModeBar": False},
                    ),
                ],
            ),
            _build_section_card(
                "Keyword Pulse",
                "Most repeated terms across the latest analyzed coverage.",
                [
                    dcc.Graph(
                        id="keyword-chart",
                        config={"displayModeBar": False},
                    ),
                ],
            ),
            _build_section_card(
                "Latest Articles",
                "Search, filter, and scan the most recent analyzed stories.",
                [
                    dash_table.DataTable(
                        id="article-table",
                        data=[],
                        columns=[
                            {"name": "title", "id": "title"},
                            {"name": "source", "id": "source"},
                            {"name": "published_at", "id": "published_at"},
                            {"name": "sentiment_label", "id": "sentiment_label"},
                            {"name": "dominant_topic_label", "id": "dominant_topic_label"},
                            {"name": "vader_compound", "id": "vader_compound"},
                        ],
                        sort_action="native",
                        filter_action="native",
                        page_size=10,
                        style_table={"overflowX": "auto"},
                        style_cell={
                            "backgroundColor": SURFACE,
                            "color": TEXT,
                            "textAlign": "left",
                            "padding": "12px 14px",
                            "minWidth": "120px",
                            "whiteSpace": "normal",
                            "border": "none",
                            "fontSize": "0.93rem",
                        },
                        style_header={
                            "backgroundColor": SURFACE_ALT,
                            "fontWeight": "700",
                            "color": TEXT,
                            "borderBottom": f"1px solid {BORDER}",
                        },
                        style_filter={
                            "backgroundColor": SURFACE_ALT,
                            "color": TEXT,
                            "borderBottom": f"1px solid {BORDER}",
                        },
                        style_data={
                            "borderBottom": f"1px solid {BORDER}",
                        },
                        style_data_conditional=[
                            {
                                "if": {"row_index": "odd"},
                                "backgroundColor": "#1b2029",
                            },
                            {
                                "if": {"filter_query": '{sentiment_label} = "positive"'},
                                "backgroundColor": "rgba(45, 212, 191, 0.14)",
                            },
                            {
                                "if": {"filter_query": '{sentiment_label} = "negative"'},
                                "backgroundColor": "rgba(230, 0, 35, 0.14)",
                            },
                        ],
                    ),
                ],
            ),
            dcc.Interval(id="dashboard-refresh", interval=30000, n_intervals=0),
            dcc.Store(id="dashboard-data", data=_serialize_dashboard_data()),
            html.Div(
                id="dashboard-last-updated",
                className="small mt-1 mb-4",
                style={"color": MUTED},
            ),
        ],
        className="dashboard-shell",
        fluid=True,
        style={"maxWidth": "1440px", "padding": "0 1.2rem 1rem 1.2rem"},
    )

    @app.callback(
        Output("dashboard-data", "data"),
        Output("dashboard-last-updated", "children"),
        Input("dashboard-refresh", "n_intervals"),
    )
    def refresh_dashboard_data(n_intervals: int) -> tuple[dict, str]:
        """Refresh serialized dashboard data from SQLite on an interval.

        Args:
            n_intervals: Number of completed interval ticks.

        Returns:
            Serialized dashboard data and a last-updated label.
        """

        del n_intervals
        timestamp = pd.Timestamp.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
        return _serialize_dashboard_data(), f"Last refreshed: {timestamp}"

    @app.callback(
        Output("metric-total", "children"),
        Output("metric-trending", "children"),
        Output("metric-sentiment", "children"),
        Output("metric-topic", "children"),
        Output("trending-badges", "children"),
        Output("topic-filter", "options"),
        Output("topic-filter", "value"),
        Output("article-table", "data"),
        Input("dashboard-data", "data"),
        State("topic-filter", "value"),
    )
    def update_dashboard_summary(
        payload: dict, selected_topics: list[str] | None
    ) -> tuple[dbc.Card, dbc.Card, dbc.Card, dbc.Card, list, list[dict], list[str], list[dict]]:
        """Update metric cards, badges, filter options, and table contents.

        Args:
            payload: Serialized dashboard data.
            selected_topics: Currently selected topics.

        Returns:
            Updated summary components and table data.
        """

        analyzed_df = pd.DataFrame(payload.get("analyzed", []))
        topic_freq_df = pd.DataFrame(payload.get("topic_freq", []))
        trending_topics = payload.get("trending_topics", [])

        total_articles = len(analyzed_df)
        visible_trending_topics, trending_count, has_active_trends = _resolve_trending_topics(
            trending_topics
        )
        avg_sentiment = (
            f"{analyzed_df['vader_compound'].astype(float).mean():.2f}"
            if not analyzed_df.empty
            else "0.00"
        )
        dominant_topic = (
            analyzed_df["dominant_topic_label"].mode().iat[0]
            if not analyzed_df.empty
            else "No data"
        )
        dominant_topic_value, dominant_topic_caption = _topic_metric_parts(
            dominant_topic
        )
        topics = (
            sorted(topic_freq_df["topic"].dropna().unique().tolist())
            if not topic_freq_df.empty
            else []
        )
        resolved_topics = [topic for topic in (selected_topics or []) if topic in topics]

        badges = []
        for topic in visible_trending_topics:
            if topic["spike_score"] > 3:
                badge_style = {
                    "backgroundColor": "rgba(45, 212, 191, 0.16)",
                    "color": "#99f6e4",
                }
            elif topic["spike_score"] > 1.5:
                badge_style = {
                    "backgroundColor": "rgba(245, 158, 11, 0.18)",
                    "color": "#fcd34d",
                }
            else:
                badge_style = {
                    "backgroundColor": "rgba(255, 255, 255, 0.08)",
                    "color": "#d6dae1",
                }
            label_prefix = "" if has_active_trends else "Watching "
            badges.append(
                dbc.Badge(
                    f"{label_prefix}{_topic_display_label(str(topic['topic']))} ({topic['spike_score']})",
                    className="me-2 mb-2",
                    pill=True,
                    style={
                        **badge_style,
                        "fontWeight": "600",
                        "padding": "0.7rem 0.95rem",
                        "borderRadius": "999px",
                        "border": f"1px solid {BORDER}",
                    },
                )
            )
        if not badges:
            badges = [
                dbc.Badge(
                    "No active spikes",
                    pill=True,
                    style={
                        "backgroundColor": "rgba(255, 255, 255, 0.08)",
                        "color": "#d6dae1",
                        "padding": "0.7rem 0.95rem",
                        "borderRadius": "999px",
                        "border": f"1px solid {BORDER}",
                    },
                )
            ]

        table_df = analyzed_df.head(50).copy()
        if not table_df.empty:
            table_df["dominant_topic_label"] = table_df["dominant_topic_label"].map(
                _topic_display_label
            )

        return (
            _build_metric_card("Total Articles Analyzed", str(total_articles)),
            _build_metric_card(
                "Trending Topics Count" if has_active_trends else "Topics In Watchlist",
                str(trending_count),
            ),
            _build_metric_card("Average Sentiment Score", avg_sentiment),
            _build_metric_card(
                "Most Dominant Topic",
                dominant_topic_value,
                dominant_topic_caption,
            ),
            badges,
            [
                {"label": _topic_display_label(topic), "value": topic}
                for topic in topics
            ],
            resolved_topics,
            table_df.to_dict("records"),
        )

    @app.callback(
        Output("topic-frequency-chart", "figure"),
        Output("sentiment-chart", "figure"),
        Output("keyword-chart", "figure"),
        Input("dashboard-data", "data"),
        Input("topic-filter", "value"),
    )
    def update_dashboard_figures(payload: dict, selected_topics: list[str]) -> tuple[go.Figure, go.Figure, go.Figure]:
        """Update the dashboard figures from serialized data.

        Args:
            payload: Serialized dashboard data.
            selected_topics: Topics selected in the dropdown.

        Returns:
            Updated topic, sentiment, and keyword figures.
        """

        topic_freq_df = pd.DataFrame(payload.get("topic_freq", []))
        sentiment_df = pd.DataFrame(payload.get("sentiment_trend", []))
        keyword_df = pd.DataFrame(payload.get("top_keywords", []))
        if not topic_freq_df.empty:
            topic_freq_df = topic_freq_df.copy()
            topic_freq_df["topic"] = topic_freq_df["topic"].map(_topic_display_label)
        resolved_topics = [_topic_display_label(topic) for topic in (selected_topics or [])]
        return (
            _build_topic_figure(topic_freq_df, resolved_topics),
            _build_sentiment_figure(sentiment_df),
            _build_keyword_figure(keyword_df),
        )

    return app


def main() -> None:
    """Run the standalone SignalScope dashboard.

    Args:
        None.

    Returns:
        None.
    """

    db_file = Path(DB_PATH)
    if not db_file.exists():
        logger.warning("Database not found at %s. Run the pipeline first.", db_file)
    app = create_app()
    app.run(debug=False, port=8050)


if __name__ == "__main__":
    main()
