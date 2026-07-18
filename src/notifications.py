import requests

from .config import Config
from .logger import Logger


def send_discord_notification(message: str, is_error: bool = False):
    """Post a status update to the configured Discord webhook, if any."""
    webhook_url = Config.DISCORD_WEBHOOK_URL
    if not webhook_url:
        return

    try:
        emoji = "❌" if is_error else "✅"
        payload = {"content": f"{emoji} {message}"}
        response = requests.post(webhook_url, json=payload, timeout=10)
        if response.status_code >= 300:
            Logger.warning(f"Discord notification returned HTTP {response.status_code}")
    except Exception as e:
        Logger.warning(f"Failed to send Discord notification: {e}")
