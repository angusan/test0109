from __future__ import annotations

import logging
import os

import httpx

from src.sources.rss import Article

logger = logging.getLogger(__name__)

GITHUB_MODELS_URL = "https://models.inference.ai.azure.com/chat/completions"
MODEL = "gpt-4o-mini"


def get_api_key() -> str:
    return os.environ.get("GITHUB_TOKEN", "")


def summarize_articles(articles: list[Article]) -> str:
    if not articles:
        return "今天沒有找到相關的 AI Agent 文章。"

    api_key = get_api_key()
    if not api_key:
        logger.warning("No GITHUB_TOKEN set, skipping AI summarization")
        return _format_without_ai(articles)

    # Group articles by category
    grouped: dict[str, list[Article]] = {}
    for a in articles:
        grouped.setdefault(a.category, []).append(a)

    # Build article list for the prompt
    article_text = _build_article_text(articles)

    prompt = f"""你是一位 AI Agent 領域的技術編輯。以下是今天蒐集到的文章和資訊，請幫我：

1. 篩選出最重要、最值得閱讀的 10-15 篇（如果總數不足就全部保留）
2. 為每篇產生 2-3 句的中文摘要
3. 依重要性排序
4. 分類整理（公司動態、框架更新、研究論文、GitHub 熱門專案、業界新聞）

輸出格式要求（Telegram MarkdownV2 相容）：
- 使用粗體標題
- 每篇包含：標題、來源、摘要、連結
- 結尾附上一句話總結今天 AI Agent 領域的整體動態

今天的文章列表：
{article_text}
"""

    try:
        result = _call_github_models(api_key, prompt)
        return result
    except Exception:
        logger.error("AI summarization failed, falling back to simple format", exc_info=True)
        return _format_without_ai(articles)


def _build_article_text(articles: list[Article]) -> str:
    lines = []
    for i, a in enumerate(articles, 1):
        lines.append(f"{i}. [{a.category}] {a.title}")
        lines.append(f"   來源: {a.source}")
        lines.append(f"   連結: {a.url}")
        if a.summary:
            lines.append(f"   摘要: {a.summary[:200]}")
        lines.append("")
    return "\n".join(lines)


def _call_github_models(api_key: str, prompt: str) -> str:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": "你是 AI Agent 技術領域的專業編輯，擅長中文技術寫作。"},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.3,
        "max_tokens": 4000,
    }

    with httpx.Client(timeout=120) as client:
        resp = client.post(GITHUB_MODELS_URL, json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]


def _format_without_ai(articles: list[Article]) -> str:
    """Fallback: simple formatting without AI summarization."""
    lines = [f"📋 AI Agent 每日資訊（共 {len(articles)} 篇）\n"]

    category_names = {
        "company": "🏢 公司動態",
        "framework": "🔧 框架更新",
        "people": "👤 重要人物",
        "academic": "📄 學術研究",
        "news": "📰 業界新聞",
        "github": "⭐ GitHub 熱門",
    }

    grouped: dict[str, list[Article]] = {}
    for a in articles:
        grouped.setdefault(a.category, []).append(a)

    for cat, cat_articles in grouped.items():
        header = category_names.get(cat, f"📌 {cat}")
        lines.append(f"\n{header}")
        lines.append("─" * 20)
        for a in cat_articles[:5]:
            lines.append(f"• {a.title}")
            lines.append(f"  {a.url}")
        if len(cat_articles) > 5:
            lines.append(f"  ...還有 {len(cat_articles) - 5} 篇")

    return "\n".join(lines)
