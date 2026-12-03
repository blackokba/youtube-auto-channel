"""
llm.py - استدعاء عام لنماذج اللغة وإرجاع JSON، بترتيب مزودين مع إعادة محاولة:
Groq -> Gemini -> OpenAI. يُستعمل في كتابة السكريبتات الطويلة (عدة طلبات متتالية).
"""
import time

import requests

from src.config import Config
from src.logger import Logger
from src.models import gemini_post, groq_post
from src.stickman_script import parse_json


def _groq(system, user, max_tokens, temperature):
    resp = groq_post({"temperature": temperature, "max_tokens": max_tokens,
                      "response_format": {"type": "json_object"},
                      "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]},
                     timeout=120)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


def _gemini(system, user, max_tokens, temperature):
    resp = gemini_post({"contents": [{"role": "user", "parts": [{"text": user}]}],
                        "systemInstruction": {"parts": [{"text": system}]},
                        "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens,
                                             "responseMimeType": "application/json"}},
                       timeout=120)
    resp.raise_for_status()
    return resp.json()["candidates"][0]["content"]["parts"][0]["text"]


def _openai(system, user, max_tokens, temperature):
    from src.openai_integration import OPENAI_URL, MODEL
    resp = requests.post(
        OPENAI_URL,
        headers={"Authorization": f"Bearer {Config.OPENAI_API_KEY}", "Content-Type": "application/json"},
        json={"model": MODEL, "temperature": temperature, "max_tokens": max_tokens,
              "response_format": {"type": "json_object"},
              "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]},
        timeout=90)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


def providers():
    chain = []
    if Config.GROQ_API_KEY:
        chain.append(("Groq", _groq))
    if Config.GEMINI_API_KEY:
        chain.append(("Gemini", _gemini))
    if Config.OPENAI_API_KEY:
        chain.append(("OpenAI", _openai))
    return chain


def chat_json(system, user, validate=None, max_tokens=4000, temperature=0.7, attempts=3):
    """
    يجرّب كل مزوّد (حتى attempts مرات) ويرجّع أول JSON يمر من validate(data)->data|None.
    يرجّع None لو فشل الكل.
    """
    for name, fn in providers():
        for attempt in range(1, attempts + 1):
            try:
                data = parse_json(fn(system, user, max_tokens, temperature))
                if validate:
                    data = validate(data)
                if data:
                    return data
                Logger.warning(f"{name}: response failed validation (attempt {attempt})")
            except requests.HTTPError as e:
                status = e.response.status_code if e.response is not None else 0
                body = (e.response.text[:200] if e.response is not None else "")
                Logger.warning(f"{name}: HTTP {status} (attempt {attempt}) {body.replace(chr(10), ' ')}")
                if status == 429 and "insufficient_quota" in body:
                    break               # لا رصيد: لا فائدة من الانتظار
                if status == 429 and attempt < attempts:
                    wait = 20
                    try:
                        wait = min(60, float(e.response.headers.get("retry-after", 20)))
                    except (TypeError, ValueError):
                        pass
                    time.sleep(wait)
                elif status in (401, 403, 404):
                    break               # مفتاح خاطئ أو نموذج غير موجود: لا فائدة من إعادة المحاولة
            except Exception as e:
                Logger.warning(f"{name}: {e} (attempt {attempt})")
    return None
