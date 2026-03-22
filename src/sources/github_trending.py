from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

import httpx
import yaml

from src.sources.rss import Article

logger = logging.getLogger(__name__)

CONFIG_PATH = "config/sources.yaml"
GITHUB_SEARCH_API = "https://api.github.com/search/repositories"


def load_config() -> dict:
    with open(CONFIG_PATH) as f:
        config = yaml.safe_load(f)
    return config.get("github_trending", {})


def fetch_trending_repos() -> list[Article]:
    config = load_config()
    queries = config.get("search_queries", ["ai agent"])
    min_stars = config.get("min_stars", 50)
    created_within_days = config.get("created_within_days", 7)

    since_date = (datetime.now(timezone.utc) - timedelta(days=created_within_days)).strftime("%Y-%m-%d")

    articles: list[Article] = []
    seen_urls: set[str] = set()

    for query in queries:
        try:
            repos = _search_repos(query, min_stars, since_date)
            for repo in repos:
                url = repo["html_url"]
                if url in seen_urls:
                    continue
                seen_urls.add(url)

                articles.append(
                    Article(
                        title=f"[GitHub] {repo['full_name']}",
                        url=url,
                        source="GitHub Trending",
                        category="github",
                        summary=f"⭐ {repo['stargazers_count']} | {repo.get('description', 'No description')}",
                        published=_parse_iso_date(repo.get("created_at")),
                    )
                )
        except Exception:
            logger.warning("Failed to search GitHub for query: %s", query, exc_info=True)

    # Sort by stars descending
    articles.sort(key=lambda a: _extract_stars(a.summary), reverse=True)
    logger.info("Found %d trending GitHub repos", len(articles))
    return articles[:20]  # Top 20


def _search_repos(query: str, min_stars: int, since_date: str) -> list[dict]:
    q = f"{query} created:>{since_date} stars:>={min_stars}"
    params = {"q": q, "sort": "stars", "order": "desc", "per_page": 10}

    with httpx.Client(timeout=30) as client:
        resp = client.get(GITHUB_SEARCH_API, params=params, headers={"Accept": "application/vnd.github.v3+json"})
        resp.raise_for_status()
        return resp.json().get("items", [])


def _parse_iso_date(date_str: str | None) -> datetime | None:
    if not date_str:
        return None
    try:
        return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
    except Exception:
        return None


def _extract_stars(summary: str) -> int:
    try:
        parts = summary.split("|")[0]
        return int(parts.replace("⭐", "").strip())
    except Exception:
        return 0
