"""
groq_integration.py - يولّد سكريبت الفيديو الكامل عبر Groq API (Llama 3.3 70B):
3 أسئلة منفصلة (كل واحد بأسطر Terminal + كويز + narration خاص بيه)
+ عنوان/وصف/tags عامين للفيديو كامل.

المخرج (dict):
  {
    "questions": [
        {"lines": [...], "narration": "...", "quiz_question": "...",
         "quiz_options": [...3], "quiz_answer_index": 0},
        ... (3 عناصر)
    ],
    "title": "...", "description": "...", "tags": [...]
  }
"""
import json
import requests

from src.config import Config
from src.logger import Logger

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "llama-3.3-70b-versatile"

SYSTEM_PROMPT = """You are writing scripts for a YouTube Shorts channel styled as \
a "hacker terminal" that reveals surprising facts through 3 SEPARATE quick quiz \
questions, all connected to one broad topic. Each question gets exactly 20 seconds \
in the final video: the viewer sees terminal-style text appear (narrated aloud), \
then has a few seconds to think, then the correct answer is revealed.

Output ONLY valid JSON (no markdown fences, no preamble), with these exact keys:

- "questions": an array of EXACTLY 3 objects, each with:
    - "lines": array of 3-5 short terminal-style strings (max 40 chars each),
      using "$" for command-style lines and ">" for output-style lines.
    - "narration": the spoken narration for THIS question only, natural spoken
      style, 10-14 seconds worth of speech (roughly 25-38 words), matching the
      "lines" content, written in the target language.
    - "quiz_question": one short quiz question related to this sub-topic (max 90 chars).
    - "quiz_options": array of exactly 3 short answer options (max 40 chars each).
    - "quiz_answer_index": integer 0, 1, or 2 - index of the correct option.

- "title": catchy YouTube Shorts title for the WHOLE video, max 90 characters,
  include 1 relevant emoji AND end with the hashtag #shorts.
- "description": 2-3 sentences description with a call to action to subscribe,
  followed on a new line by 4-6 relevant hashtags (each starting with #, space
  separated, lowercase, no spaces inside a hashtag, always include #shorts).
- "tags": array of 6-10 relevant lowercase tags (no # symbol), include "shorts".

The 3 questions should feel like a connected mini-series on the same broad topic
(e.g. 3 different surprising facts about it), each self-contained and clear on
its own. Write ALL text fields in the target language specified by the user.
Keep content factual, safe, beginner-friendly, and non-controversial.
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
        f"Generate the JSON now, with exactly 3 questions."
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
        "max_tokens": 2000,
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
        resp = requests.post(GROQ_URL, headers=headers, json=payload, timeout=40)
        resp.raise_for_status()
        raw = resp.json()["choices"][0]["message"]["content"].strip()

        if raw.startswith("```"):
            raw = raw.strip("`")
            if raw.lower().startswith("json"):
                raw = raw[4:]

        data = json.loads(raw)

        if "questions" not in data or len(data["questions"]) != 3:
            Logger.warning("Groq response does not contain exactly 3 questions")
            return None

        for q in data["questions"]:
            for key in ("lines", "narration", "quiz_question", "quiz_options", "quiz_answer_index"):
                if key not in q:
                    Logger.warning(f"Groq question missing key: {key}")
                    return None

        for key in ("title", "description", "tags"):
            if key not in data:
                Logger.warning(f"Groq response missing top-level key: {key}")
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
                "You suggest ONE short, catchy, surprising broad educational video "
                "topic (under 12 words) that can be split into 3 related quiz "
                "questions, for a general-knowledge Shorts channel. Output ONLY "
                "the topic text, nothing else, no quotes."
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
