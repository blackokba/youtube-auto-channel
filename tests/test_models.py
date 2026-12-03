"""اختبار اكتشاف النماذج تلقائيًا عند 404 (ردود وهمية). تشغيل:  python tests/test_models.py"""
import json
import os
import sys
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.config import Config

Config.GROQ_API_KEY = "k"
Config.GEMINI_API_KEY = "k"
from src import models


class R:
    def __init__(self, status=200, payload=None, text=""):
        self.status_code, self._p, self.text = status, payload or {}, text or json.dumps(payload or {})

    def json(self):
        return self._p

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(self.status_code)


# 1) Groq: النموذج الافتراضي 404 -> اكتشاف -> نجاح بنموذج جديد (مع تعديل معاملات gpt-oss)
models.reset_cache()
sent = []


def groq_post(url, **kw):
    sent.append(kw["json"])
    return R(404) if kw["json"]["model"] == Config.GROQ_MODEL else R(200, {"choices": []})


def groq_get(url, **kw):
    return R(200, {"data": [{"id": "whisper-large-v3"}, {"id": "openai/gpt-oss-safeguard-20b"},
                            {"id": "openai/gpt-oss-20b"}, {"id": "qwen/qwen3.6-27b"}]})


with mock.patch.object(models.requests, "post", side_effect=groq_post), \
     mock.patch.object(models.requests, "get", side_effect=groq_get):
    r = models.groq_post({"max_tokens": 1000, "response_format": {"type": "json_object"}, "messages": []})
assert r.status_code == 200 and sent[0]["model"] == "openai/gpt-oss-120b" and sent[1]["model"] == "openai/gpt-oss-20b"
assert sent[1]["reasoning_effort"] == "low" and sent[1]["max_tokens"] == 2500
assert models.groq_model() == "openai/gpt-oss-20b"          # يُحفظ للطلبات التالية

# 2) Groq: 400 بسبب المعاملات الاختيارية -> إعادة بدونها
models.reset_cache()
sent.clear()


def groq_400(url, **kw):
    sent.append(kw["json"])
    return R(400) if "response_format" in kw["json"] else R(200, {"choices": []})


with mock.patch.object(models.requests, "post", side_effect=groq_400):
    r = models.groq_post({"max_tokens": 500, "response_format": {"type": "json_object"}, "messages": []})
assert r.status_code == 200 and len(sent) == 2 and "response_format" not in sent[1]

# 3) Gemini: 404 -> أحدث نموذج flash مستقر من القائمة (يتجاهل embedding والصور)
models.reset_cache()
urls = []


def gem_post(url, **kw):
    urls.append(url)
    return R(404) if f"/{Config.GEMINI_MODEL}:" in url else R(200, {"candidates": []})


def gem_get(url, **kw):
    ms = ["gemini-2.0-flash", "gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-embedding-001",
          "gemini-3.1-flash-image-preview", "gemini-3.1-flash-tts-preview"]
    return R(200, {"models": [{"name": f"models/{m}", "supportedGenerationMethods": ["generateContent"]} for m in ms]})


with mock.patch.object(models.requests, "post", side_effect=gem_post), \
     mock.patch.object(models.requests, "get", side_effect=gem_get):
    r = models.gemini_post({"contents": []})
assert r.status_code == 200 and "/gemini-3.8-flash:" in urls[-1], urls

# 4) Gemini TTS: يفضّل المستقر على التجريبي
with mock.patch.object(models.requests, "get", side_effect=lambda u, **k: R(200, {"models": [
        {"name": "models/gemini-2.5-flash-preview-tts", "supportedGenerationMethods": ["generateContent"]},
        {"name": "models/gemini-3.1-flash-tts-preview", "supportedGenerationMethods": ["generateContent"]},
        {"name": "models/gemini-3.8-flash-tts", "supportedGenerationMethods": ["generateContent"]},
        {"name": "models/gemini-3.8-flash", "supportedGenerationMethods": ["generateContent"]}]})):
    assert models.gemini_tts_discover() == "gemini-3.8-flash-tts"
    assert models.gemini_tts_discover(exclude={"gemini-3.8-flash-tts"}) == "gemini-3.1-flash-tts-preview"
models.reset_cache()
print("MODEL DISCOVERY TESTS PASSED")
