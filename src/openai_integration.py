"""
openai_integration.py - المزود الاحتياطي الثالث: OpenAI API.
كيتفعل غير لو فشل Groq و Gemini جميعًا.
"""
import json
import requests

from src.config import Config
from src.logger import Logger
from src.ai_prompts import SYSTEM_PROMPT, build_user_prompt, validate_script

OPENAI_URL = "https://api.openai.com/v1/chat/completions"
MODEL = "gpt-4o-mini"


def generate_story_with_openai(topic, format_type="quiz"):
    """
    يرجّع dict بنفس صيغة Groq، أو None عند الفشل.
    """
    if not Config.OPENAI_API_KEY:
        return None

    payload = {
        "model": MODEL,
        "temperature": 0.7,
        "max_tokens": 2000,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_prompt(topic, format_type)},
        ],
    }
    headers = {
        "Authorization": f"Bearer {Config.OPENAI_API_KEY}",
        "Content-Type": "application/json",
    }

    try:
        resp = requests.post(OPENAI_URL, headers=headers, json=payload, timeout=40)
        resp.raise_for_status()
        raw = resp.json()["choices"][0]["message"]["content"].strip()

        data = json.loads(raw)

        if not validate_script(data):
            Logger.warning("OpenAI response failed validation")
            return None

        Logger.info("Script generated via OpenAI (fallback provider)")
        return data

    except Exception as e:
        Logger.warning(f"OpenAI API call failed: {e}")
        return None
