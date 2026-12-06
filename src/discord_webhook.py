"""Send messages to a Discord channel through a webhook."""

import os

import requests
from dotenv import load_dotenv

load_dotenv()
WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL", "")


def send_message(text: str) -> None:
    """Post a message to the Discord channel through the webhook."""
    response = requests.post(WEBHOOK_URL, json={"content": text}, timeout=10)
    response.raise_for_status()
