"""Send messages to a Discord channel through a webhook."""

import requests


def send_message(webhook_url: str, text: str) -> None:
    """Post a message to the Discord channel behind this webhook URL."""
    response = requests.post(webhook_url, json={"content": text}, timeout=10)
    response.raise_for_status()