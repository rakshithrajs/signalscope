"""Application settings and shared logging configuration."""

from __future__ import annotations

import logging
import os
from pathlib import Path


def _load_dotenv(dotenv_path: Path) -> None:
    """Load simple KEY=VALUE pairs from a local .env file into os.environ.

    Args:
        dotenv_path: Path to the .env file.

    Returns:
        None.
    """

    if not dotenv_path.exists():
        return

    for raw_line in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
LOG_DIR = BASE_DIR / "logs"

_load_dotenv(BASE_DIR / ".env")

DATA_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)

NEWS_API_KEY: str = os.getenv("NEWS_API_KEY", "MOCK")
NEWSDATA_API_KEY: str = os.getenv("NEWSDATA_API_KEY", "MOCK")
DB_PATH: str = str(DATA_DIR / "news.db")
LOG_PATH: str = str(LOG_DIR / "signalscope.log")
NUM_TOPICS: int = 10
TOP_KEYWORDS_PER_TOPIC: int = 10
TRENDING_WINDOW_HOURS: int = 24
SPIKE_THRESHOLD: float = 2.0
SENTIMENT_LABELS: dict[str, float] = {"positive": 0.05, "negative": -0.05}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[
        logging.FileHandler(Path(LOG_PATH)),
        logging.StreamHandler(),
    ],
)

logger = logging.getLogger("signalscope")
