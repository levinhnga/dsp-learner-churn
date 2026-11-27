"""Send Microsoft Teams notifications. An empty webhook is logged only."""

from __future__ import annotations

import logging

import requests

logger = logging.getLogger(__name__)


def send_teams(webhook_url: str | None, title: str, text: str) -> bool:
    """Post a MessageCard. Return True when a webhook accepted the payload."""
    payload = {
        "@type": "MessageCard",
        "@context": "https://schema.org/extensions",
        "summary": title,
        "title": title,
        "text": text,
    }
    if not webhook_url:
        logger.info("Teams webhook is empty; alert not sent. %s %s", title, text)
        return False
    response = requests.post(webhook_url, json=payload, timeout=15)
    response.raise_for_status()
    return True
