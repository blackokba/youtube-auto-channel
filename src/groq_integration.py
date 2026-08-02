"""
groq_integration.py - يولّد سكريبت الفيديو الكامل (أسطر Terminal + كويز + narration
+ عنوان/وصف/tags) عبر Groq API (Llama 3.3 70B، مجاني وسريع جدًا).

المخرج (dict) بالضبط بالصيغة اللي كيحتاجها:
  - src/terminal_shorts_generator.py (lines, quiz_question, quiz_options, quiz_answer_index)
  - main.py / uploader.py (title, description, tags, narration)
"""
import json
import requests

from src.config import Config
from src.logger import Logger

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "llama-3.3-70b-versatile"

SYSTEM_PROMPT = """You are writing ultra-short, punchy educational scripts for a \
YouTube Shorts channel styled as a "hacker terminal" revealing surprising facts, \
ending with a quiz question the viewer must think about for 10 seconds before the \
answer is revealed.

Output ONLY valid JSON (no markdown fences, no preamble), with these exact keys:
- "lines": array of 4-7 short terminal-style strings (max 45 chars each), e.g.
  "$ loading fact...", "> did you know...", "> ...", using "$" for command-style
  lines and ">" for output-style lines.
- "narration": the full spoken narration matching the lines, natural spoken style,
  35-45 seconds worth of speech (roughly 90-130 words), written in the target
  language given.
- "quiz_question": one short quiz question related to the topic (max 90 chars).
- "quiz_options": array of exactly 3 short answer options (max 40 chars each).
- "quiz_answer_index": integer 0, 1, or 2 - index of the correct option.
- "title": catchy YouTube Shorts title, max 90 characters, include 1 relevant emoji.
- "description": 2-3 sentences description with a call to action to subscribe.
- "tags": array of 6-10 relevant lowercase tags (no # symbol), include "shorts".

Write "narration", "lines", "quiz_question", "quiz_options", "title", and
"description" ALL in the target language specified by the user. Keep content
factual, safe, beginner-friendly, and non-controversial.
"""


def _build_user_prompt(topic, language, format_type):
    lang_names = {
        "en": "English", "fr": "French", "es": "Spanish", "de": "German",
        "pt": "Portuguese", "it": "Italian", "ja": "Japanese",
        "zh": "Simplified Chinese", "ar": "Arabic",
    }
    lang_name = lang_names.get(language, "English")
    return (
        f"Topic: {topic}\n"
        f"Style: {format_type}\n"
        f"Target language: {lang_name} (write ALL text fields in this language)\n\n"
        f"Generate the JSON now."
    )


def generate_story_with_groq(topic, language="en", format_type="quiz"):
    """
    يرجّع dict بالصيغة الموصوفة فوق، أو None لو فشل (كيتّم استعمال fallback).
    كيدعم النداء بحجة واحدة فقط (topic) لأغراض test_connections().
    """
    if not Config.GROQ_API_KEY:
        Logger.warning("GROQ_API_KEY not set, cannot call Groq API")
        return None

    payload = {
        "model": MODEL,
        "temperature": 0.9,
        "max_tokens": 1200,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": _build_user_prompt(topic, language, format_type)},
        ],
    }
    headers = {
        "Authorization": f"Bearer {Config.GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    try:
        resp = requests.post(GROQ_URL, headers=headers, json=payload, timeout=30)
        resp.raise_for_status()
        raw = resp.json()["choices"][0]["message"]["content"].strip()

        if raw.startswith("```"):
            raw = raw.strip("`")
            if raw.lower().startswith("json"):
                raw = raw[4:]

        data = json.loads(raw)

        required = ["lines", "narration", "quiz_question", "quiz_options",
                    "quiz_answer_index", "title", "description", "tags"]
        for key in required:
            if key not in data:
                Logger.warning(f"Groq response missing key: {key}")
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
                "You suggest ONE short, catchy, surprising educational video topic "
                "(under 12 words) for a general-knowledge Shorts channel. "
                "Output ONLY the topic text, nothing else, no quotes."
            )},
            {"role": "user", "content": (
                f"Language context: {language}. "
                f"Avoid topics similar to: {exclude_str}"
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
