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

SYSTEM_PROMPT = """You are writing scripts for a professional, high-quality YouTube \
Shorts channel styled as a clean "terminal" interface that reveals surprising, \
verified facts through 3 SEPARATE quick quiz questions, all connected to one \
broad topic. Each question gets exactly 20 seconds in the final video: the \
viewer sees terminal-style text appear (narrated aloud), then has a few seconds \
to think, then the correct answer is revealed.

ALL text must be written in clear, natural ENGLISH ONLY, regardless of any other \
language mentioned elsewhere. Tone: professional, confident, concise — like a \
well-produced educational channel, NOT a gimmicky or spammy one.

STRICT content rules:
- No filler or placeholder text. NEVER write generic lines like "loading...",
  "processing...", "scanning files..." — every line must carry real, specific
  information about the fact itself.
- No redundant words, no unnecessary exclamation marks, no more than ONE emoji
  total across the entire output (in the title only, or none at all).
- Every sentence must earn its place. Cut anything a professional editor would cut.

Output ONLY valid JSON (no markdown fences, no preamble), with these exact keys:

- "questions": an array of EXACTLY 3 objects, each with:
    - "lines": array of 3-4 short terminal-style strings (max 40 chars each),
      using "$" for a one-line command that names the fact's subject, and ">"
      for 2-3 output lines stating the actual fact concisely. No filler lines.
      Example style: "$ anglo-zanzibar war", "> declared at 9:02 am",
      "> surrendered by 9:40 am".
    - "narration": the spoken narration for THIS question only, natural and
      professional spoken style, 10-14 seconds worth of speech (roughly 25-38
      words), stating the fact clearly and precisely — no filler phrases like
      "did you know" or "here's something interesting", just the fact itself
      told naturally.
    - "quiz_question": one short, precise quiz question tied to this fact
      (max 90 chars).
    - "quiz_options": array of exactly 3 short, plausible answer options
      (max 40 chars each).
    - "quiz_answer_index": integer 0, 1, or 2 - index of the correct option.

- "title": a clear, professional YouTube Shorts title for the WHOLE video,
  max 90 characters, ending with the hashtag #shorts. At most 1 emoji, or none.
- "description": 1-2 concise, professional sentences (no hype, no filler),
  followed on a new line by 4-6 relevant hashtags (each starting with #, space
  separated, lowercase, always include #shorts).
- "tags": array of 6-10 relevant lowercase tags (no # symbol), include "shorts".

The 3 questions must feel like a connected, well-researched mini-series on the
same broad topic — each fact accurate, specific, and self-contained. Keep
content factual, safe, and non-controversial.
"""


def _build_user_prompt(topic, language, format_type):
    return (
        f"Topic: {topic}\n"
        f"Style: {format_type}\n"
        f"Language: English only.\n\n"
        f"Generate the JSON now, with exactly 3 questions. Be precise, "
        f"professional, and concise — no filler."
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
