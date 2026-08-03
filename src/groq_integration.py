"""
groq_integration.py - المزود الأول (الأساسي) لتوليد سكريبت الفيديو.
Llama 3.3 70B عبر Groq API — مجاني وسريع جدًا.
"""
import json
import requests

from src.config import Config
from src.logger import Logger
from src.ai_prompts import SYSTEM_PROMPT, build_user_prompt, validate_script

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "llama-3.3-70b-versatile"


def generate_story_with_groq(topic, language="en", format_type="quiz"):
    """
    يرجّع dict بصيغة {questions, title, description, tags} أو None عند الفشل.
    """
    if not Config.GROQ_API_KEY:
        Logger.warning("GROQ_API_KEY not set, cannot call Groq API")
        return None

    payload = {
        "model": MODEL,
        "temperature": 0.7,
        "max_tokens": 2000,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_prompt(topic, format_type)},
        ],
    }
    headers = {
        "Authorization": f"Bearer {Config.GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    try:
        resp = requests.post(GROQ_URL, headers=headers, json=payload, timeout=40)
        resp.raise_for_status()
        raw = resp.json()["choices"][0]["message"]["content"].strip()

        if raw.startswith("```"):
            raw = raw.strip("`")
            if raw.lower().startswith("json"):
                raw = raw[4:]

        data = json.loads(raw)

        if not validate_script(data):
            Logger.warning("Groq response failed validation (structure or generic answers)")
            return None

        return data

    except Exception as e:
        Logger.warning(f"Groq API call failed: {e}")
        return None


def suggest_ai_topic(language, exclude_topics=None):
    """
    يسأل Groq يقترح موضوع قصير وجذاب (مستعمل من src/topic_finder.py).
    يرجّع string أو None.
    """
    if not Config.GROQ_API_KEY:
        return None

    exclude_topics = exclude_topics or []
    exclude_str = "; ".join(exclude_topics[-15:]) if exclude_topics else "none"

    payload = {
        "model": MODEL,
        "temperature": 1.0,
        "max_tokens": 60,
        "messages": [
            {"role": "system", "content": (
                "You suggest ONE short, catchy, real educational video topic "
                "(under 12 words) that can be split into 3 related REAL trivia "
                "facts, for a general-knowledge Shorts channel. Output ONLY "
                "the topic text, nothing else, no quotes."
            )},
            {"role": "user", "content": (
                f"Avoid topics similar to: {exclude_str}. English only."
            )},
        ],
    }
    headers = {
        "Authorization": f"Bearer {Config.GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    try:
        resp = requests.post(GROQ_URL, headers=headers, json=payload, timeout=20)
        resp.raise_for_status()
        topic = resp.json()["choices"][0]["message"]["content"].strip().strip('"')
        return topic if topic else None
    except Exception as e:
        Logger.warning(f"Groq topic suggestion failed: {e}")
        return None
