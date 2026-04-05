"""Data ingestion utilities for article collection and persistence."""

from __future__ import annotations

import logging
import random
import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import requests

from config.settings import DB_PATH, NEWSDATA_API_KEY, NEWS_API_KEY

logger = logging.getLogger(__name__)

TOPIC_BLUEPRINTS: dict[str, dict[str, list[str]]] = {
    "artificial intelligence": {
        "titles": [
            "AI labs race to deploy multimodal assistants across enterprise workflows",
            "Chipmakers expand infrastructure as generative AI demand accelerates",
            "Hospitals test clinical copilots to streamline patient triage decisions",
            "Regulators debate safeguards for frontier AI model releases",
            "Startups build domain-specific AI agents for finance and operations",
            "Universities rethink curricula as machine learning tools reshape research",
        ],
        "descriptions": [
            "Executives, researchers, and policy teams are weighing how artificial intelligence can automate repetitive analysis without introducing hidden compliance risks, model hallucinations, or expensive infrastructure bottlenecks across large organizations.",
            "Developers are combining retrieval systems, smaller tuned models, and human review loops to improve reliability, while investors keep tracking whether revenue growth can justify the mounting compute costs behind enterprise deployments.",
            "New pilot programs show that AI tools can speed up document summarization, code generation, and multilingual support, but leaders still need transparent evaluation metrics before moving critical decisions into production systems.",
            "The latest product launches highlight a broader shift from experimental chatbots to integrated operational tooling, where model governance, latency, security reviews, and employee training all determine whether adoption scales responsibly.",
            "Analysts say the most durable advantage may come from proprietary data pipelines and well-defined workflows rather than raw model size, because businesses increasingly want practical automation instead of novelty demonstrations.",
        ],
    },
    "climate change": {
        "titles": [
            "Cities accelerate flood defenses as extreme rainfall disrupts transport",
            "Energy planners revisit grid resilience after record-breaking heat waves",
            "Carbon markets face scrutiny over quality and verification standards",
            "Farmers adapt crop strategy as drought cycles intensify",
            "Coastal insurers raise alarms over mounting climate-related losses",
            "Manufacturers invest in lower-emission supply chains amid regulation shifts",
        ],
        "descriptions": [
            "Local officials are balancing urgent infrastructure spending with long-term adaptation plans as storms, heat, and sea-level pressures expose weak points in housing, roads, and public utilities across major regions.",
            "Scientists continue to warn that climate change is amplifying the frequency and severity of weather disruptions, pushing governments and private operators to invest in storage, forecasting, and resilient construction standards.",
            "Business leaders are under pressure to quantify emissions reductions with greater transparency because investors and regulators increasingly want comparable data on offsets, renewable procurement, and operational climate exposure.",
            "Agricultural producers are testing drought-resistant crops, precision irrigation, and updated planting schedules, yet supply uncertainty remains high when extreme weather collides with fragile global trade and food distribution systems.",
            "The policy debate now centers on whether adaptation finance can keep pace with rising physical risks, especially in sectors where delayed upgrades could multiply insurance costs and long-run economic damage.",
        ],
    },
    "global economy": {
        "titles": [
            "Central banks signal caution as inflation data cools unevenly",
            "Shipping volumes hint at fragile recovery in global trade demand",
            "Labor markets remain resilient despite slower corporate hiring plans",
            "Manufacturing surveys show mixed outlook across major economies",
            "Currency swings complicate earnings forecasts for multinational firms",
            "Consumer spending trends split between essentials and discretionary goods",
        ],
        "descriptions": [
            "Economists are parsing conflicting indicators on inflation, employment, and industrial output to determine whether the global economy is headed for a soft landing or a slower period of uneven regional growth.",
            "Multinational companies are revising supply plans as freight costs, exchange-rate volatility, and shifting demand patterns make forecasting harder, especially for firms exposed to both consumer cycles and commodity markets.",
            "Recent reports suggest services activity remains relatively durable, but export-heavy manufacturers are still confronting inventory adjustments, weaker order books, and uncertainty around interest-rate paths in several large economies.",
            "Policy makers are watching wage growth and credit conditions closely because tighter financing can delay investment even when headline inflation improves, creating a more fragile backdrop for productivity and hiring.",
            "Analysts say the most important question is whether household consumption can stay firm enough to offset weaker business sentiment, particularly where high borrowing costs continue to pressure discretionary spending.",
        ],
    },
    "public health": {
        "titles": [
            "Public health agencies expand surveillance for seasonal respiratory outbreaks",
            "Hospitals trial predictive staffing tools to manage emergency demand",
            "Researchers report progress on next-generation vaccine platforms",
            "Mental health services seek capacity upgrades after demand surge",
            "Officials target faster detection of foodborne illness clusters",
            "Health systems rethink preparedness after lessons from recent outbreaks",
        ],
        "descriptions": [
            "Public health leaders are investing in earlier detection, better lab coordination, and clearer communication strategies so they can respond faster when infectious disease signals begin rising across communities.",
            "Hospitals and clinics are trying to balance staffing shortages with rising demand by improving operational forecasting, telehealth capacity, and data-sharing agreements that support quicker patient routing decisions.",
            "Researchers say advances in vaccine design, wastewater surveillance, and pathogen sequencing could improve preparedness, but only if funding and public trust remain strong after several years of strained health systems.",
            "Officials are also paying closer attention to mental health, chronic disease, and supply resilience because public health performance increasingly depends on broader system capacity rather than emergency response alone.",
            "Experts argue that better integration between local agencies, primary care providers, and public communication teams will be essential if future outbreaks are to be contained before hospital pressure intensifies.",
        ],
    },
    "geopolitics": {
        "titles": [
            "Regional summit spotlights shifting alliances and defense coordination",
            "Trade restrictions deepen strategic competition between major powers",
            "Diplomats push for ceasefire framework amid escalating border tensions",
            "Sanctions debate intensifies as energy security concerns grow",
            "Election results reshape foreign policy expectations across the region",
            "Military exercises draw scrutiny from neighboring governments and markets",
        ],
        "descriptions": [
            "Governments are reassessing alliances, supply security, and defense posture as geopolitical tensions affect trade flows, energy planning, and cross-border investment decisions in multiple strategic corridors.",
            "Diplomatic efforts continue alongside sanctions threats and military signaling, leaving businesses and policy analysts to interpret whether recent moves represent tactical pressure or a deeper long-term realignment.",
            "Markets are reacting to each new round of negotiations because commodity pricing, shipping routes, and sovereign risk can shift quickly when political disputes broaden beyond bilateral disagreements into regional blocs.",
            "Analysts note that domestic politics now plays a larger role in foreign policy execution, making negotiations less predictable and raising the importance of intelligence on coalition stability and public sentiment.",
            "The immediate concern for investors and security officials is whether short-term escalation will spill into supply chains, cyber operations, or critical infrastructure that underpins broader economic confidence.",
        ],
    },
    "cybersecurity": {
        "titles": [
            "Cybersecurity teams race to patch critical cloud identity vulnerabilities",
            "Ransomware crews target supply chain software in coordinated campaign",
            "Security chiefs warn about AI-assisted phishing at enterprise scale",
            "Banks tighten vendor controls after third-party breach disclosures",
            "Governments publish new resilience standards for critical infrastructure",
            "Incident responders track stealthier malware in managed service networks",
        ],
        "descriptions": [
            "Security teams are focusing on identity controls, vendor access, and incident response speed as attackers exploit complexity across cloud platforms, collaboration suites, and outsourced software supply chains.",
            "Recent breach investigations show that small configuration gaps can create large downstream exposure, especially when privileged accounts, stale credentials, and delayed patching converge in high-value enterprise environments.",
            "Organizations are also confronting more convincing phishing and social-engineering attacks aided by automation, which means awareness training alone is not enough without stronger authentication and anomaly detection.",
            "Regulators increasingly expect boards to understand cyber risk as an operational resilience issue, pushing companies to improve tabletop exercises, reporting procedures, and evidence of recovery readiness after major incidents.",
            "Analysts believe the next wave of cybersecurity spending will favor tools that reduce analyst fatigue, improve asset visibility, and connect threat intelligence directly to practical remediation workflows.",
        ],
    },
    "space exploration": {
        "titles": [
            "Space agencies coordinate lunar cargo plans ahead of new missions",
            "Commercial launch providers expand cadence despite orbital congestion concerns",
            "Astronomers analyze fresh telescope data for signs of distant atmospheres",
            "Satellite operators compete to deliver faster earth observation insights",
            "Reusable rocket milestones reshape economics of deep-space missions",
            "Scientists outline next steps for sample return and planetary defense",
        ],
        "descriptions": [
            "Space exploration efforts are entering a more commercial phase, with agencies and private companies aligning on launch services, lunar infrastructure, and data products that can support both science and industry.",
            "Mission planners are juggling cost, reliability, and orbital traffic management as satellite deployment increases, creating fresh debate over debris mitigation, licensing standards, and long-term sustainability in space.",
            "New telescope observations and robotic mission updates are expanding what researchers can learn about planetary systems, atmospheric chemistry, and the feasibility of more ambitious exploration timelines.",
            "Investors remain interested because reusable launch systems and in-orbit services could lower mission costs, though revenue models still depend heavily on government contracts and proven operational execution.",
            "Scientists argue that planetary defense, communications resilience, and earth observation will keep space programs strategically relevant even when speculative commercial narratives cool down.",
        ],
    },
}

SOURCE_POOL = [
    "Reuters",
    "BBC",
    "TechCrunch",
    "Bloomberg",
    "The Guardian",
    "Wired",
    "AP News",
]


def _deduplicate_articles_by_url(
    articles: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Remove duplicate article dictionaries by URL while preserving order.

    Args:
        articles: Candidate article records.

    Returns:
        A URL-deduplicated article list.
    """

    seen_urls: set[str] = set()
    deduplicated: list[dict[str, Any]] = []
    for article in articles:
        url = article.get("url")
        if not url or url in seen_urls:
            continue
        seen_urls.add(url)
        deduplicated.append(article)
    return deduplicated


def _resolve_date_range(
    lookback_days: int | None,
    now: datetime | None = None,
) -> tuple[str | None, str | None]:
    """Convert a lookback window into API-friendly date strings.

    Args:
        lookback_days: Number of days to look back from now.
        now: Optional current timestamp for deterministic tests.

    Returns:
        A tuple of ISO date strings in UTC, or `(None, None)` when disabled.
    """

    if not lookback_days or lookback_days <= 0:
        return None, None

    current_time = now or datetime.now(UTC)
    start_date = (current_time - timedelta(days=lookback_days)).date().isoformat()
    end_date = current_time.date().isoformat()
    return start_date, end_date


def get_db_connection(db_path: str) -> sqlite3.Connection:
    """Create a SQLite connection for the configured database path.

    Args:
        db_path: File path to the SQLite database.

    Returns:
        A configured SQLite connection with row access by column name.
    """

    db_file = Path(db_path)
    db_file.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_file)
    conn.row_factory = sqlite3.Row
    return conn


def reset_database(db_path: str) -> None:
    """Delete the SQLite database file if it exists.

    Args:
        db_path: File path to the SQLite database.

    Returns:
        None.
    """

    db_file = Path(db_path)
    if db_file.exists():
        db_file.unlink()
        logger.info("Deleted existing database at %s.", db_file)


def create_tables(conn: sqlite3.Connection) -> None:
    """Create the articles table if it does not already exist.

    Args:
        conn: Active SQLite connection.

    Returns:
        None.
    """

    with conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS articles (
                id INTEGER PRIMARY KEY,
                title TEXT,
                description TEXT,
                source TEXT,
                published_at TEXT,
                url TEXT UNIQUE,
                fetched_at TEXT
            )
            """
        )


def fetch_from_newsapi(
    query: str,
    api_key: str,
    page_size: int = 100,
    max_results: int = 100,
    from_date: str | None = None,
    to_date: str | None = None,
) -> list[dict[str, Any]]:
    """Fetch articles from the NewsAPI everything endpoint.

    Args:
        query: Search query sent to NewsAPI.
        api_key: API key used for authentication.
        page_size: Maximum articles per request page.
        max_results: Maximum number of returned articles across pages.
        from_date: Optional lower publication-date bound in `YYYY-MM-DD`.
        to_date: Optional upper publication-date bound in `YYYY-MM-DD`.

    Returns:
        A list of normalized article dictionaries or an empty list on failure.
    """

    try:
        normalized: list[dict[str, Any]] = []
        page = 1

        while len(normalized) < max_results:
            params: dict[str, Any] = {
                "q": query,
                "apiKey": api_key,
                "pageSize": min(page_size, max_results - len(normalized)),
                "page": page,
                "language": "en",
                "sortBy": "publishedAt",
            }
            if from_date:
                params["from"] = from_date
            if to_date:
                params["to"] = to_date

            response = requests.get(
                "https://newsapi.org/v2/everything",
                params=params,
                timeout=30,
            )
            response.raise_for_status()
            payload = response.json()
            articles = payload.get("articles", [])
            if not articles:
                break
            normalized.extend(
                [
                    {
                        "title": article.get("title"),
                        "description": article.get("description"),
                        "source": (article.get("source") or {}).get("name", "Unknown"),
                        "publishedAt": article.get("publishedAt"),
                        "url": article.get("url"),
                    }
                    for article in articles
                ]
            )
            if len(articles) < params["pageSize"]:
                break
            page += 1

        normalized = normalized[:max_results]
        logger.info("Fetched %s articles for query '%s'.", len(normalized), query)
        return normalized
    except (requests.RequestException, ValueError) as exc:
        logger.warning("NewsAPI fetch failed for query '%s': %s", query, exc)
        return []


def fetch_from_newsdataio(
    query: str,
    api_key: str,
    max_results: int = 30,
    from_date: str | None = None,
    to_date: str | None = None,
) -> list[dict[str, Any]]:
    """Fetch articles from the NewsData.io latest endpoint.

    Args:
        query: Search query sent to NewsData.io.
        api_key: API key used for authentication.
        max_results: Maximum number of returned articles across paginated requests.
        from_date: Optional lower publication-date bound in `YYYY-MM-DD`.
        to_date: Optional upper publication-date bound in `YYYY-MM-DD`.

    Returns:
        A list of normalized article dictionaries or an empty list on failure.
    """

    normalized: list[dict[str, Any]] = []
    next_page: str | None = None
    endpoint = (
        "https://newsdata.io/api/1/archive"
        if from_date or to_date
        else "https://newsdata.io/api/1/latest"
    )

    try:
        while len(normalized) < max_results:
            params = {
                "apikey": api_key,
                "q": query,
                "language": "en",
            }
            if from_date:
                params["from_date"] = from_date
            if to_date:
                params["to_date"] = to_date
            if next_page:
                params["page"] = next_page

            response = requests.get(
                endpoint,
                params=params,
                timeout=30,
            )
            response.raise_for_status()
            payload = response.json()
            results = payload.get("results", [])
            normalized.extend(
                [
                    {
                        "title": article.get("title"),
                        "description": article.get("description")
                        or article.get("content")
                        or article.get("snippet")
                        or article.get("ai_summary"),
                        "source": article.get("source_name")
                        or article.get("source_id")
                        or "Unknown",
                        "publishedAt": article.get("pubDate"),
                        "url": article.get("link"),
                    }
                    for article in results
                ]
            )
            next_page = payload.get("nextPage")
            if not next_page or not results:
                break

        normalized = normalized[:max_results]
        logger.info("Fetched %s NewsData.io articles for query '%s'.", len(normalized), query)
        return normalized
    except requests.HTTPError as exc:
        status_code = exc.response.status_code if exc.response is not None else None
        if status_code == 403 and endpoint.endswith("/archive"):
            logger.warning(
                "NewsData.io archive access was denied for query '%s'. "
                "Historical lookback requires a NewsData.io plan with archive access. "
                "Use a paid archive-enabled key or run with --api-key for NewsAPI.",
                query,
            )
        else:
            logger.warning("NewsData.io fetch failed for query '%s': %s", query, exc)
        return []
    except (requests.RequestException, ValueError) as exc:
        logger.warning("NewsData.io fetch failed for query '%s': %s", query, exc)
        return []


def generate_mock_articles(n: int = 200, days_span: int = 14) -> list[dict[str, str]]:
    """Generate deterministic mock articles spanning seven news domains.

    Args:
        n: Number of mock articles to generate.
        days_span: Number of days across which to spread article timestamps.

    Returns:
        A list of article dictionaries suitable for downstream NLP processing.
    """

    random.seed(42)
    now = datetime.now(UTC)
    max_days = max(1, days_span - 1)
    topics = list(TOPIC_BLUEPRINTS.keys())
    articles: list[dict[str, str]] = []

    for index in range(n):
        topic = topics[index % len(topics)]
        blueprint = TOPIC_BLUEPRINTS[topic]
        title = random.choice(blueprint["titles"])
        description_parts = random.sample(blueprint["descriptions"], k=3)
        published_at = now - timedelta(
            days=random.randint(0, max_days),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59),
        )
        articles.append(
            {
                "title": f"{title} #{index + 1}",
                "description": " ".join(description_parts),
                "source": random.choice(SOURCE_POOL),
                "publishedAt": published_at.isoformat(),
                "url": f"https://example.com/{topic.replace(' ', '-')}/{index + 1}",
            }
        )

    logger.info("Generated %s deterministic mock articles.", len(articles))
    return articles


def save_articles(conn: sqlite3.Connection, articles: list[dict[str, Any]]) -> int:
    """Persist article dictionaries into SQLite using INSERT OR IGNORE.

    Args:
        conn: Active SQLite connection.
        articles: Article payloads to be inserted.

    Returns:
        The count of newly inserted rows.
    """

    inserted = 0
    fetched_at = datetime.now(UTC).isoformat()
    with conn:
        for article in articles:
            cursor = conn.execute(
                """
                INSERT OR IGNORE INTO articles (
                    title,
                    description,
                    source,
                    published_at,
                    url,
                    fetched_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    article.get("title"),
                    article.get("description"),
                    article.get("source", "Unknown"),
                    article.get("publishedAt") or article.get("published_at"),
                    article.get("url"),
                    fetched_at,
                ),
            )
            inserted += int(cursor.rowcount > 0)
    logger.info("Inserted %s new articles into SQLite.", inserted)
    return inserted


def run_ingestion(
    use_mock: bool = True,
    api_key_override: str | None = None,
    lookback_days: int | None = None,
) -> None:
    """Run article ingestion and persist the results into SQLite.

    Args:
        use_mock: Whether to use generated mock data instead of NewsAPI.
        api_key_override: Optional API key override for live requests.
        lookback_days: Optional number of days to request from live sources.

    Returns:
        None.
    """

    logger.info("Starting ingestion. use_mock=%s", use_mock)
    target_article_count = 300
    newsapi_key = api_key_override or NEWS_API_KEY
    newsdata_key = NEWSDATA_API_KEY
    from_date, to_date = _resolve_date_range(lookback_days)
    with get_db_connection(DB_PATH) as conn:
        create_tables(conn)
        if use_mock:
            articles = generate_mock_articles(
                target_article_count,
                days_span=lookback_days or 14,
            )
        else:
            articles: list[dict[str, Any]] = []
            if api_key_override:
                for topic in TOPIC_BLUEPRINTS:
                    articles.extend(
                        fetch_from_newsapi(
                            topic,
                            newsapi_key,
                            max_results=100,
                            from_date=from_date,
                            to_date=to_date,
                        )
                    )
                    if len(articles) >= target_article_count:
                        break
            elif newsdata_key != "MOCK":
                for topic in TOPIC_BLUEPRINTS:
                    articles.extend(
                        fetch_from_newsdataio(
                            topic,
                            newsdata_key,
                            max_results=30,
                            from_date=from_date,
                            to_date=to_date,
                        )
                    )
                    if len(articles) >= target_article_count:
                        break
            else:
                for topic in TOPIC_BLUEPRINTS:
                    articles.extend(
                        fetch_from_newsapi(
                            topic,
                            newsapi_key,
                            max_results=100,
                            from_date=from_date,
                            to_date=to_date,
                        )
                    )
                    if len(articles) >= target_article_count:
                        break
            articles = _deduplicate_articles_by_url(articles)
            articles = articles[:target_article_count]
            if not articles:
                logger.warning(
                    "Live ingestion returned no articles. Falling back to mock data."
                )
                articles = generate_mock_articles(target_article_count)
        save_articles(conn, articles)
    logger.info("Ingestion completed.")
