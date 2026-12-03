"""
models.py - اختيار نماذج الذكاء الاصطناعي واستدعاؤها مع اكتشاف تلقائي.

لماذا؟ المزودون يوقفون نماذجهم باستمرار (Groq أوقف llama-3.3-70b-versatile في 16/8/2026،
وGemini قيّد/أعاد توجيه نماذج 2.0 و2.5). كتابة اسم نموذج ثابت يعني تعطل المشروع كل بضعة أشهر.
هنا: اسم افتراضي حديث + قابل للتغيير بمتغير بيئة + عند أي 404 نسأل المزوّد عن قائمة نماذجه
ونختار الأنسب تلقائيًا ونكمل دون تدخل.
"""
import re

import requests

from src.config import Config
from src.logger import Logger

GROQ_BASE = "https://api.groq.com/openai/v1"
GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta"

_cache = {}


# ============================================================== Groq
def _groq_rank(model_id):
    m = model_id.lower()
    if any(x in m for x in ("whisper", "guard", "safeguard", "tts", "orpheus", "embed", "compound", "vision")):
        return None
    for i, pat in enumerate(("openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen", "llama-3.3", "llama")):
        if pat in m:
            return i
    return 9


def groq_discover(exclude=()):
    """يسأل Groq عن النماذج المتاحة ويرجّع أفضل واحد غير المستبعد، أو None."""
    try:
        resp = requests.get(f"{GROQ_BASE}/models", headers={"Authorization": f"Bearer {Config.GROQ_API_KEY}"},
                            timeout=30)
        resp.raise_for_status()
        ids = [m["id"] for m in resp.json().get("data", []) if m.get("active", True)]
    except Exception as e:
        Logger.warning(f"Groq model discovery failed: {e}")
        return None
    ranked = sorted((r, i) for i in ids if i not in exclude and (r := _groq_rank(i)) is not None)
    Logger.info(f"Groq models available (best first): {[i for _, i in ranked][:5]}")
    return ranked[0][1] if ranked else None


def groq_model():
    return _cache.get("groq") or Config.GROQ_MODEL


def groq_post(payload, timeout=60):
    """
    POST إلى Groq chat/completions. يعوّض تلقائيًا:
      404 -> يكتشف نموذجًا متاحًا ويعيد المحاولة | 400 -> يعيد بدون المعاملات الاختيارية.
    يرجّع requests.Response (قد يكون خطأ؛ المستدعي يتحقق).
    """
    url = f"{GROQ_BASE}/chat/completions"
    headers = {"Authorization": f"Bearer {Config.GROQ_API_KEY}", "Content-Type": "application/json"}
    payload = dict(payload)
    model, tried, stripped = groq_model(), set(), False
    resp = None
    for _ in range(5):
        body = dict(payload, model=model)
        if "gpt-oss" in model:
            body.setdefault("reasoning_effort", "low")           # نماذج التفكير: نقلّل التفكير لتوفير الرموز
            body["max_tokens"] = int(body.get("max_tokens", 1000)) + 1500
        else:
            body.pop("reasoning_effort", None)
        if stripped:
            body.pop("response_format", None)
            body.pop("reasoning_effort", None)
        resp = requests.post(url, headers=headers, json=body, timeout=timeout)
        if resp.status_code == 404:
            tried.add(model)
            nxt = groq_discover(exclude=tried)
            if nxt:
                Logger.warning(f"Groq model '{model}' not found - switching to '{nxt}'")
                model = _cache["groq"] = nxt
                continue
        elif resp.status_code == 400 and not stripped and ("response_format" in body or "reasoning_effort" in body):
            stripped = True
            continue
        break
    return resp


# ============================================================== Gemini
def _gemini_rank(name):
    m = re.match(r"^models/gemini-(\d+(?:\.\d+)?)-flash(-lite)?$", name)
    if not m:
        return None
    return (-float(m.group(1)), 0 if m.group(2) else 1)       # الأحدث أولًا، ثم lite (حصة مجانية أوسع)


def gemini_discover(exclude=()):
    try:
        resp = requests.get(f"{GEMINI_BASE}/models?key={Config.GEMINI_API_KEY}&pageSize=200", timeout=30)
        resp.raise_for_status()
        items = resp.json().get("models", [])
    except Exception as e:
        Logger.warning(f"Gemini model discovery failed: {e}")
        return None
    names = [m["name"] for m in items if "generateContent" in m.get("supportedGenerationMethods", [])]
    ranked = sorted((r, n.split("/", 1)[1]) for n in names
                    if n.split("/", 1)[1] not in exclude and (r := _gemini_rank(n)) is not None)
    Logger.info(f"Gemini text models available (best first): {[n for _, n in ranked][:5]}")
    return ranked[0][1] if ranked else None


def gemini_model():
    return _cache.get("gemini") or Config.GEMINI_MODEL


def gemini_post(payload, timeout=90):
    """POST إلى Gemini generateContent مع اكتشاف نموذج بديل عند 404."""
    model, tried = gemini_model(), set()
    resp = None
    for _ in range(5):
        resp = requests.post(f"{GEMINI_BASE}/models/{model}:generateContent?key={Config.GEMINI_API_KEY}",
                             json=payload, timeout=timeout)
        if resp.status_code == 404:
            tried.add(model)
            nxt = gemini_discover(exclude=tried)
            if nxt:
                Logger.warning(f"Gemini model '{model}' not found - switching to '{nxt}'")
                model = _cache["gemini"] = nxt
                continue
        break
    return resp


def gemini_tts_discover(exclude=()):
    """أحدث نموذج TTS مستقر ثم تجريبي."""
    try:
        resp = requests.get(f"{GEMINI_BASE}/models?key={Config.GEMINI_API_KEY}&pageSize=200", timeout=30)
        resp.raise_for_status()
        items = resp.json().get("models", [])
    except Exception as e:
        Logger.warning(f"Gemini TTS model discovery failed: {e}")
        return None
    cands = []
    for m in items:
        name = m["name"].split("/", 1)[1]
        if "tts" in name and name not in exclude and "generateContent" in m.get("supportedGenerationMethods", []):
            ver = re.search(r"gemini-(\d+(?:\.\d+)?)", name)
            cands.append((0 if "preview" not in name else 1, -(float(ver.group(1)) if ver else 0), name))
    cands.sort()
    Logger.info(f"Gemini TTS models available (best first): {[c[2] for c in cands][:4]}")
    return cands[0][2] if cands else None


def gemini_tts_model():
    return _cache.get("gemini_tts") or Config.GEMINI_TTS_MODEL


def set_gemini_tts_model(name):
    _cache["gemini_tts"] = name


def reset_cache():
    _cache.clear()
