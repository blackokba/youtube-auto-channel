"""Trending topic discovery using Groq AI (free, fast).
Layered fallbacks: Groq brainstorm -> static list.
"""
import random
from typing import Optional, List

from .config import Config
from .logger import Logger
from .groq_integration import generate_topic_with_groq

_LANGUAGE_NAMES = {
    "ar": "Arabic", "en": "English", "es": "Spanish", "fr": "French",
    "de": "German", "pt": "Portuguese", "it": "Italian",
    "ja": "Japanese", "zh": "Chinese",
}


def find_topic(language: str, static_topics: List[str], used_topics: List[str]) -> str:
    """Return a topic for `language`, preferring Groq AI, then static list."""

    # Essayer Groq d'abord
    ai_topic = generate_topic_with_groq(language, used_topics)
    if ai_topic and ai_topic not in used_topics:
        Logger.success(f"AI topic ({language}): {ai_topic}")
        return ai_topic

    # Fallback sur liste statique
    available = [t for t in static_topics if t not in used_topics] or static_topics
    chosen = random.choice(available)
    Logger.info(f"Static topic ({language}): {chosen}")
    return chosen
