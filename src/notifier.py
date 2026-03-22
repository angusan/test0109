from __future__ import annotations

import logging
import os

import httpx

logger = logging.getLogger(__name__)

TELEGRAM_API = "https://api.telegram.org"
MAX_MESSAGE_LENGTH = 4096


def send_telegram_message(text: str) -> bool:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "")

    if not token or not chat_id:
        logger.error("TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID not set")
        return False

    url = f"{TELEGRAM_API}/bot{token}/sendMessage"

    # Split long messages
    chunks = _split_message(text)
    success = True

    with httpx.Client(timeout=30) as client:
        for chunk in chunks:
            payload = {
                "chat_id": chat_id,
                "text": chunk,
                "parse_mode": "Markdown",
                "disable_web_page_preview": True,
            }
            try:
                resp = client.post(url, json=payload)
                resp.raise_for_status()
                logger.info("Telegram message sent successfully")
            except Exception:
                logger.error("Failed to send Telegram message", exc_info=True)
                # Retry without parse_mode in case of markdown issues
                payload["parse_mode"] = ""
                try:
                    resp = client.post(url, json=payload)
                    resp.raise_for_status()
                except Exception:
                    logger.error("Retry without markdown also failed", exc_info=True)
                    success = False

    return success


def _split_message(text: str) -> list[str]:
    if len(text) <= MAX_MESSAGE_LENGTH:
        return [text]

    chunks = []
    lines = text.split("\n")
    current = ""

    for line in lines:
        if len(current) + len(line) + 1 > MAX_MESSAGE_LENGTH:
            if current:
                chunks.append(current)
            current = line
        else:
            current = f"{current}\n{line}" if current else line

    if current:
        chunks.append(current)

    return chunks
