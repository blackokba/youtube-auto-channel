"""Groq-powered content generation - 100% free, ultra-fast.
Uses Llama 3.3 70B, Mixtral, or other models via Groq API.
Falls back to templates if no key or request fails.
"""
import os
import json
import re
from typing import Optional

from .config import Config
from .logger import Logger

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

_LANGUAGE_NAMES = {
    "ar": "Arabic", "en": "English", "es": "Spanish", "fr": "French",
    "de": "German", "pt": "Portuguese", "it": "Italian",
    "ja": "Japanese", "zh": "Chinese",
}


def _call_groq(messages: list, model: str = "llama-3.3-70b-versatile", 
               temperature: float = 0.7, json_mode: bool = False) -> Optional[str]:
    """Call Groq API with messages."""
    if not Config.GROQ_API_KEY:
        return None

    try:
        import requests
        headers = {
            "Authorization": f"Bearer {Config.GROQ_API_KEY}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": 2048,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        response = requests.post(GROQ_API_URL, headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]
    except Exception as e:
        Logger.warning(f"Groq API call failed: {e}")
        return None


def generate_story_with_groq(topic: str, language: str = None) -> Optional[str]:
    """Generate a narration script via Groq."""
    language = language or Config.LANGUAGE
    language_name = _LANGUAGE_NAMES.get(language, language)

    messages = [
        {"role": "system", "content": f"You are a creative YouTube Shorts scriptwriter. Write in {language_name}."},
        {"role": "user", "content": (
            f'Write a short, engaging YouTube Shorts narration script in {language_name} '
            f'about: "{topic}". '
            'Keep it factual, punchy, and about 5-7 sentences (roughly 25-35 seconds of speech '
            'at a natural pace). Return narration text only - no title, no hashtags, no emojis, '
            'no markdown.'
        )}
    ]

    return _call_groq(messages)


def generate_quiz_with_groq(topic: str, language: str = None) -> Optional[dict]:
    """Generate a quiz QCM via Groq with strict JSON output."""
    language = language or Config.LANGUAGE
    language_name = _LANGUAGE_NAMES.get(language, language)

    messages = [
        {"role": "system", "content": f"You are a quiz creator. Write in {language_name}. Reply with ONLY valid JSON."},
        {"role": "user", "content": (
            f'Create a multiple-choice trivia quiz question in {language_name} related to: "{topic}". '
            'Reply with ONLY valid JSON in exactly this shape: '
            '{"question": "...", "options": ["...", "...", "...", "..."], "correct_index": 0, '
            '"explanation": "one short sentence explaining the answer"} '
            '"correct_index" is the 0-based index of the correct option in "options".'
        )}
    ]

    response = _call_groq(messages, json_mode=True)
    if not response:
        return None

    try:
        return json.loads(response)
    except json.JSONDecodeError:
        Logger.warning(f"Failed to parse Groq quiz JSON: {response[:200]}")
        return None


def generate_wyr_with_groq(topic: str, language: str = None) -> Optional[dict]:
    """Generate Would You Rather content via Groq."""
    language = language or Config.LANGUAGE
    language_name = _LANGUAGE_NAMES.get(language, language)

    messages = [
        {"role": "system", "content": f"You are a creative content creator. Write in {language_name}. Reply with ONLY valid JSON."},
        {"role": "user", "content": (
            f'Create a "Would you rather" dilemma in {language_name}, loosely inspired by: "{topic}". '
            'Reply with ONLY valid JSON: {"option_a": "...", "option_b": "..."}. '
            'Keep each option under 12 words.'
        )}
    ]

    response = _call_groq(messages, json_mode=True)
    if not response:
        return None

    try:
        return json.loads(response)
    except json.JSONDecodeError:
        return None


def generate_ranking_with_groq(topic: str, language: str = None, n: int = 5) -> Optional[dict]:
    """Generate Top-N ranking content via Groq."""
    language = language or Config.LANGUAGE
    language_name = _LANGUAGE_NAMES.get(language, language)

    messages = [
        {"role": "system", "content": f"You are a list creator. Write in {language_name}. Reply with ONLY valid JSON."},
        {"role": "user", "content": (
            f'Create a "Top {n}" countdown list in {language_name} related to: "{topic}". '
            'Reply with ONLY valid JSON: '
            '{"title": "Top ' + str(n) + ' ...", "items": ["item shown first (rank ' + str(n) + ')", '
            '"...", "item shown last (rank 1, the best)"]}. '
            f'"items" must have exactly {n} short entries (under 10 words each), ordered from rank {n} down to rank 1.'
        )}
    ]

    response = _call_groq(messages, json_mode=True)
    if not response:
        return None

    try:
        return json.loads(response)
    except json.JSONDecodeError:
        return None


def generate_news_with_groq(topic: str, language: str = None) -> Optional[dict]:
    """Generate news-style content via Groq."""
    language = language or Config.LANGUAGE
    language_name = _LANGUAGE_NAMES.get(language, language)

    messages = [
        {"role": "system", "content": f"You are a news anchor. Write in {language_name}. Reply with ONLY valid JSON."},
        {"role": "user", "content": (
            f'Write a short "breaking news" style script in {language_name} about: "{topic}". '
            'Reply with ONLY valid JSON: '
            '{"headline": "short punchy headline, max 8 words", '
            '"body": "2-3 sentence news body", '
            '"narration": "full spoken narration combining headline and body"}'
        )}
    ]

    response = _call_groq(messages, json_mode=True)
    if not response:
        return None

    try:
        data = json.loads(response)
        if not data.get("narration"):
            data["narration"] = f"{data.get('headline', '')}. {data.get('body', '')}"
        return data
    except json.JSONDecodeError:
        return None


def generate_text_message_with_groq(topic: str, language: str = None) -> Optional[dict]:
    """Generate text message conversation via Groq."""
    language = language or Config.LANGUAGE
    language_name = _LANGUAGE_NAMES.get(language, language)

    messages = [
        {"role": "system", "content": f"You are a dialogue writer. Write in {language_name}. Reply with ONLY valid JSON."},
        {"role": "user", "content": (
            f'Write a short fictional text-message conversation (4 to 6 messages, alternating between '
            f'two people labeled "A" and "B") in {language_name}, inspired by: "{topic}". '
            'Reply with ONLY valid JSON: '
            '{"messages": [{"sender": "A", "text": "..."}, {"sender": "B", "text": "..."}]}'
        )}
    ]

    response = _call_groq(messages, json_mode=True)
    if not response:
        return None

    try:
        return json.loads(response)
    except json.JSONDecodeError:
        return None


def generate_topic_with_groq(language: str = None, avoid: list = None) -> Optional[str]:
    """Generate a fresh topic idea via Groq."""
    language = language or Config.LANGUAGE
    language_name = _LANGUAGE_NAMES.get(language, language)
    avoid_text = "; ".join(avoid[-15:]) if avoid else "none"

    messages = [
        {"role": "system", "content": f"You are a trending topic researcher. Write in {language_name}."},
        {"role": "user", "content": (
            f"Suggest ONE short topic phrase (5-10 words, in {language_name}) for a "
            "YouTube Shorts video about a surprising, current, or generally "
            "trending fact, trivia item, or 'did you know' style topic. "
            f"Avoid these already-used topics: {avoid_text}. "
            "Reply with ONLY the topic phrase, nothing else."
        )}
    ]

    response = _call_groq(messages)
    if response:
        return response.strip().strip('"')
    return None
