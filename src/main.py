from __future__ import annotations

import logging
from datetime import datetime, timezone

from src.sources.rss import fetch_recent_articles
from src.sources.github_trending import fetch_trending_repos
from src.summarizer import summarize_articles
from src.notifier import send_telegram_message

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def main():
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    logger.info("=== AI Agent Daily Digest: %s ===", today)

    # 1. Fetch articles from RSS feeds
    logger.info("Fetching RSS articles...")
    rss_articles = fetch_recent_articles(hours=24)
    logger.info("Got %d RSS articles", len(rss_articles))

    # 2. Fetch trending GitHub repos
    logger.info("Fetching GitHub trending repos...")
    github_articles = fetch_trending_repos()
    logger.info("Got %d GitHub repos", len(github_articles))

    # 3. Combine all articles
    all_articles = rss_articles + github_articles
    logger.info("Total articles: %d", len(all_articles))

    if not all_articles:
        logger.warning("No articles found today")
        return

    # 4. Summarize with AI
    logger.info("Generating AI summary...")
    digest = summarize_articles(all_articles)

    # 5. Add header
    header = f"🤖 AI Agent 每日資訊 | {today}\n{'═' * 30}\n\n"
    full_message = header + digest

    # 6. Send via Telegram
    logger.info("Sending to Telegram...")
    success = send_telegram_message(full_message)

    if success:
        logger.info("Daily digest sent successfully!")
    else:
        logger.error("Failed to send daily digest")


if __name__ == "__main__":
    main()
