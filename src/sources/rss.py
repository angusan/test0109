from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from dataclasses import dataclass

import feedparser
import yaml

logger = logging.getLogger(__name__)

CONFIG_PATH = "config/sources.yaml"


@dataclass
class Article:
    title: str
    url: str
    source: str
    category: str
    summary: str
    published: datetime | None


def load_feeds() -> list[dict]:
    with open(CONFIG_PATH) as f:
        config = yaml.safe_load(f)
    return config.get("rss_feeds", [])


def fetch_recent_articles(hours: int = 24) -> list[Article]:
    feeds = load_feeds()
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    articles: list[Article] = []

    for feed_info in feeds:
        name = feed_info["name"]
        url = feed_info["url"]
        category = feed_info.get("category", "other")

        try:
            parsed = feedparser.parse(url)
        except Exception:
            logger.warning("Failed to parse feed: %s (%s)", name, url)
            continue

        for entry in parsed.entries:
            published = _parse_date(entry)

            if published and published < cutoff:
                continue

            summary = entry.get("summary", "") or entry.get("description", "")
            # Truncate long summaries
            if len(summary) > 500:
                summary = summary[:500] + "..."

            articles.append(
                Article(
                    title=entry.get("title", "Untitled"),
                    url=entry.get("link", ""),
                    source=name,
                    category=category,
                    summary=summary,
                    published=published,
                )
            )

    logger.info("Fetched %d articles from %d feeds", len(articles), len(feeds))
    return articles


def _parse_date(entry) -> datetime | None:
    if hasattr(entry, "published_parsed") and entry.published_parsed:
        try:
            return datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
        except Exception:
            pass
    if hasattr(entry, "updated_parsed") and entry.updated_parsed:
        try:
            return datetime(*entry.updated_parsed[:6], tzinfo=timezone.utc)
        except Exception:
            pass
    return None
