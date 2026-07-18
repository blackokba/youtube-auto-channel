"""Optional Gemini-powered story generation.

Gracefully returns None (rather than raising) when no API key is configured,
the package isn't installed, or the request fails — callers should always
fall back to the built-in canned stories in that case.
"""
from typing import Optional

from .config import Config
from .logger import Logger

_LANGUAGE_NAMES = {
    "ar": "Arabic", "en": "English", "es": "Spanish", "fr": "French",
    "de": "German", "pt": "Portuguese", "it": "Italian",
    "ja": "Japanese", "zh": "Chinese",
}


def generate_story_with_gemini(topic: str) -> Optional[str]:
    """Return an AI-generated short narration script for `topic`, or None on failure."""
    if not Config.GEMINI_API_KEY:
        return None

    try:
        import google.generativeai as genai
    except ImportError:
        Logger.warning("google-generativeai not installed; falling back to built-in stories")
        return None

    try:
        genai.configure(api_key=Config.GEMINI_API_KEY)
        model = genai.GenerativeModel("gemini-1.5-flash")

        language_name = _LANGUAGE_NAMES.get(Config.LANGUAGE, "Arabic")
        prompt = (
            f"Write a short, engaging YouTube Shorts narration script in {language_name} "
            f"about: \"{topic}\". "
            "Keep it factual, punchy, and about 5-7 sentences (roughly 25-35 seconds of speech "
            "at a natural pace). Return narration text only - no title, no hashtags, no emojis, "
            "no markdown."
        )

        response = model.generate_content(prompt)
        text = (getattr(response, "text", "") or "").strip()
        return text or None

    except Exception as e:
        Logger.warning(f"Gemini generation failed, falling back to built-in stories: {e}")
        return None
