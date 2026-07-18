"""Trending topic discovery, layered with graceful fallbacks so the pipeline
never breaks even with no API keys / no internet access to Trends:

  1. Real-time Google Trends (via pytrends) for the target language/country
  2. AI-brainstormed fresh topic (Gemini), told to avoid recently used ones
  3. Static topics.txt list (the original behaviour)
"""
import random
from typing import Optional, List

from .config import Config
from .logger import Logger

# Best-effort mapping from language code to a pytrends country slug.
# pytrends.trending_searches() only supports a fixed set of countries -
# unsupported languages just skip straight to the AI/static fallback.
_TREND_COUNTRY = {
    "en": "united_states",
    "fr": "france",
    "es": "spain",
    "de": "germany",
    "pt": "brazil",
    "it": "italy",
    "ja": "japan",
    "ar": "saudi_arabia",
}

_LANGUAGE_NAMES = {
    "ar": "Arabic", "en": "English", "es": "Spanish", "fr": "French",
    "de": "German", "pt": "Portuguese", "it": "Italian",
    "ja": "Japanese", "zh": "Chinese",
}


def _get_trending_search(language: str) -> Optional[str]:
    """Pull a real trending search term from Google Trends for this language."""
    country = _TREND_COUNTRY.get(language)
    if not country:
        return None
    try:
        from pytrends.request import TrendReq
        pytrends = TrendReq(hl=language, tz=0)
        df = pytrends.trending_searches(pn=country)
        if df is not None and len(df) > 0:
            candidates = df[0].tolist()
            return random.choice(candidates[:10])
    except Exception as e:
        Logger.warning(f"pytrends lookup failed for '{language}': {e}")
    return None


def _shape_into_facts_topic(trend_term: str, language: str) -> Optional[str]:
    """Turn a raw trending search term into a 'did you know'-style facts/trivia
    topic phrase, since a bare trending search query (e.g. a sports score or
    a name) isn't directly usable as a Shorts topic."""
    if not Config.GEMINI_API_KEY:
        return trend_term  # best effort, still usable as-is
    try:
        import google.generativeai as genai
        genai.configure(api_key=Config.GEMINI_API_KEY)
        model = genai.GenerativeModel("gemini-1.5-flash")
        language_name = _LANGUAGE_NAMES.get(language, language)
        prompt = (
            f"The search term \"{trend_term}\" is currently trending. "
            f"Turn it into ONE short facts/trivia video topic phrase (5-10 words, "
            f"in {language_name}) suitable for a 'did you know' style YouTube Short. "
            "If the trending term itself isn't fact-worthy, pick an interesting "
            "fact angle loosely related to it. Reply with ONLY the topic phrase."
        )
        response = model.generate_content(prompt)
        text = (getattr(response, "text", "") or "").strip().strip('"')
        return text or trend_term
    except Exception as e:
        Logger.warning(f"Failed to shape trending term into a topic: {e}")
        return trend_term


def _get_ai_topic(language: str, avoid: List[str]) -> Optional[str]:
    """Ask Gemini to brainstorm a fresh facts/trivia topic directly, used when
    Trends has nothing usable for this language."""
    if not Config.GEMINI_API_KEY:
        return None
    try:
        import google.generativeai as genai
        genai.configure(api_key=Config.GEMINI_API_KEY)
        model = genai.GenerativeModel("gemini-1.5-flash")
        language_name = _LANGUAGE_NAMES.get(language, language)
        avoid_text = "; ".join(avoid[-15:]) if avoid else "none"
        prompt = (
            f"Suggest ONE short topic phrase (5-10 words, in {language_name}) for a "
            "YouTube Shorts video about a surprising, current, or generally "
            "trending fact, trivia item, or 'did you know' style topic. "
            f"Avoid these already-used topics: {avoid_text}. "
            "Reply with ONLY the topic phrase, nothing else."
        )
        response = model.generate_content(prompt)
        text = (getattr(response, "text", "") or "").strip().strip('"')
        return text or None
    except Exception as e:
        Logger.warning(f"AI topic brainstorm failed: {e}")
        return None


def find_topic(language: str, static_topics: List[str], used_topics: List[str]) -> str:
    """Return a topic for `language`, preferring live trends, then AI
    brainstorming, then the static topics.txt list."""

    trend_term = _get_trending_search(language)
    if trend_term:
        shaped = _shape_into_facts_topic(trend_term, language)
        if shaped and shaped not in used_topics:
            Logger.success(f"Trending topic ({language}): {shaped}")
            return shaped

    ai_topic = _get_ai_topic(language, used_topics)
    if ai_topic and ai_topic not in used_topics:
        Logger.success(f"AI-brainstormed topic ({language}): {ai_topic}")
        return ai_topic

    available = [t for t in static_topics if t not in used_topics] or static_topics
    chosen = random.choice(available)
    Logger.info(f"Falling back to static topic list ({language}): {chosen}")
    return chosen
