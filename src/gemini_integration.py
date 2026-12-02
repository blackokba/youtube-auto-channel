"""
gemini_integration.py - المزود الاحتياطي الثاني: Google Gemini API.
كيتفعل غير لو Groq فشل (بلا مفتاح، quota، أو خطأ شبكة).
"""
import json
import requests

from src.config import Config
from src.logger import Logger
from src.ai_prompts import SYSTEM_PROMPT, build_user_prompt, validate_script
from src import stickman_script

GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "gemini-2.0-flash:generateContent"
)


def generate_story_with_gemini(topic, format_type="quiz"):
    """
    يرجّع dict بنفس صيغة Groq، أو None عند الفشل.
    """
    if not Config.GEMINI_API_KEY:
        return None

    payload = {
        "contents": [
            {"role": "user", "parts": [{"text": build_user_prompt(topic, format_type)}]}
        ],
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 2000,
            "responseMimeType": "application/json",
        },
    }

    try:
        resp = requests.post(
            f"{GEMINI_URL}?key={Config.GEMINI_API_KEY}",
            json=payload, timeout=40,
        )
        resp.raise_for_status()
        raw = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()

        if raw.startswith("```"):
            raw = raw.strip("`")
            if raw.lower().startswith("json"):
                raw = raw[4:]

        data = json.loads(raw)

        if not validate_script(data):
            Logger.warning("Gemini response failed validation")
            return None

        Logger.info("Script generated via Gemini (fallback provider)")
        return data

    except Exception as e:
        Logger.warning(f"Gemini API call failed: {e}")
        return None


def generate_stickman_with_gemini(topic, format_type="explainer"):
    """سكريبت ستيك مان عبر Gemini (احتياطي). يرجّع dict منظّف أو None."""
    if not Config.GEMINI_API_KEY:
        return None

    payload = {
        "contents": [
            {"role": "user", "parts": [{"text": stickman_script.build_user_prompt(topic, format_type)}]}
        ],
        "systemInstruction": {"parts": [{"text": stickman_script.SYSTEM_PROMPT}]},
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 3000,
            "responseMimeType": "application/json",
        },
    }
    try:
        resp = requests.post(f"{GEMINI_URL}?key={Config.GEMINI_API_KEY}", json=payload, timeout=60)
        resp.raise_for_status()
        raw = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        script = stickman_script.normalize_script(stickman_script.parse_json(raw))
        if script:
            Logger.info("Stickman script generated via Gemini (fallback provider)")
        else:
            Logger.warning("Gemini stickman script failed validation; raw start: " + str(raw)[:300].replace("\n", " "))
        return script
    except Exception as e:
        Logger.warning(f"Gemini stickman call failed: {e}")
        return None
