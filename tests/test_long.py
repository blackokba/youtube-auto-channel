"""اختبارات الفيديو الطويل بلا إنترنت (ردود وهمية لـ LLM وCloudflare وGemini TTS).
تشغيل:  python tests/test_long.py"""
import base64
import io
import json
import os
import struct
import sys
import tempfile
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["ALLOW_SILENT_TTS"] = "1"

from PIL import Image
from src.config import Config

Config.GROQ_API_KEY = "fake"
Config.GEMINI_API_KEY = "fake"
Config.CLOUDFLARE_ACCOUNT_ID = "acc"
Config.CLOUDFLARE_API_TOKEN = "tok"
Config.ALLOW_SILENT_TTS = True
Config.GEMINI_TTS_PAUSE = 0
Config.LONG_TARGET_MINUTES = 3
Config.MAX_IMAGES = 4

from src import images, llm, long_script, voice
from src.generator import _with_chapters


class Resp:
    def __init__(self, status=200, payload=None, content=b"", headers=None, text=""):
        self.status_code, self._p, self.content = status, payload, content
        self.headers = headers or {"content-type": "application/json"}
        self.text = text or json.dumps(payload or {})

    def json(self):
        return self._p

    def raise_for_status(self):
        if self.status_code >= 400:
            import requests
            e = requests.HTTPError(f"{self.status_code}")
            e.response = self
            raise e


def llm_reply(obj):
    return Resp(payload={"choices": [{"message": {"content": json.dumps(obj)}}]})


def make_scene(i, words=16):
    return {"narration": " ".join(f"word{i}x{k}" for k in range(words)),
            "chars": [{"pose": ["talk", "point", "think", "shock"][i % 4]}],
            "theme": "classroom" if i % 5 == 0 else "room",
            "board": "KEY IDEA|NUMBER %d" % i if i % 5 == 0 else "",
            "visual": f"a picture of idea number {i}" if i % 4 == 0 else ""}


OUTLINE = {"title": "How Sleep Works", "description": "All about sleep.", "tags": ["Sleep", "#Brain"], "theme": "light",
           "sections": [{"heading": f"Chapter {i}", "points": [f"fact {i}a", f"fact {i}b"]} for i in range(5)],
           "bonus_points": ["bonus 1", "bonus 2", "bonus 3", "bonus 4"]}


def fake_post(url, **kw):
    if "groq" in url:
        sysmsg = kw["json"]["messages"][0]["content"]
        if "plan long" in sysmsg or "You plan long" in sysmsg:
            return llm_reply(OUTLINE)
        base = len(sysmsg) % 7
        return llm_reply({"bg_visual": "a calm night sky", "scenes": [make_scene(base + k) for k in range(11)]})
    raise AssertionError(url)


# 1) سكريبت طويل بمراحل
with mock.patch.object(llm.requests, "post", side_effect=fake_post):
    script = long_script.write_long_script("sleep", "deep_dive")
assert script and script["title"] == "How Sleep Works"
assert len(script["sections"]) >= 5 and len(script["scenes"]) >= 50
firsts = [s for s in script["scenes"] if s.get("section_start")]
assert len(firsts) == len(script["sections"]) and all(s.get("title") for s in firsts)
assert all("board" not in s and "bubble" not in s for s in firsts)
assert "stickman" in script["tags"] and "sleep" in script["tags"]

# 2) فشل مزود -> الانتقال للتالي ثم فشل كامل
calls = []


def groq_down(url, **kw):
    calls.append("groq" if "groq" in url else "gemini")
    if "groq" in url:
        return Resp(500, {})
    return Resp(payload={"candidates": [{"content": {"parts": [{"text": json.dumps(OUTLINE)}]}}]})


with mock.patch.object(llm.requests, "post", side_effect=groq_down):
    out = llm.chat_json("s", "u", long_script._validate_outline, attempts=1)
assert out and out["title"] == "How Sleep Works" and calls == ["groq", "gemini"]
with mock.patch.object(llm.requests, "post", return_value=Resp(500, {})):
    assert llm.chat_json("s", "u", None, attempts=1) is None

# 3) ميزانية الصور + نفاد الحصة + ربط الصور
png = io.BytesIO()
Image.new("RGB", (64, 64), (200, 100, 50)).save(png, "PNG")
n_calls = {"n": 0}


def cf_ok(url, **kw):
    n_calls["n"] += 1
    return Resp(payload={"result": {"image": base64.b64encode(png.getvalue()).decode()}})


bgs, vis = images.plan_budget(script, cap=4)
assert len(bgs) == 4 and vis == []
bgs, vis = images.plan_budget(script, cap=9)
assert len(bgs) == len(script["sections"]) and len(vis) == 9 - len(bgs)

tmp = tempfile.mkdtemp()
with mock.patch.object(images.requests, "post", side_effect=cf_ok), mock.patch.object(images.time, "sleep"):
    done = images.attach_images(script, tmp)
assert done == Config.MAX_IMAGES == n_calls["n"], (done, n_calls)
assert any(s.get("bg_image_path") for s in script["scenes"])
assert all(not s.get("bg_image_path") for s in script["scenes"] if s.get("board"))

quota = Resp(429, {"errors": ["daily neurons limit"]}, text="daily neurons limit reached")
cl = images.CloudflareImages()
with mock.patch.object(images.requests, "post", return_value=quota), mock.patch.object(images.time, "sleep"):
    assert cl.generate("x", os.path.join(tmp, "q.jpg")) is None
assert cl.stopped and not cl.available()

# 4) صوت: نجاح Gemini ثم فشل -> Piper (صوت صامت هنا) لكل المشاهد
pcm = struct.pack("<" + "h" * 24000, *([0] * 24000))
gem_ok = Resp(payload={"candidates": [{"content": {"parts": [{"inlineData": {
    "mimeType": "audio/L16;codec=pcm;rate=24000", "data": base64.b64encode(pcm).decode()}}]}}]})
with mock.patch.object(voice.requests, "post", return_value=gem_ok):
    files, durs, prov = voice.synthesize_scenes(["hello there", "second line"], os.path.join(tmp, "v1"))
assert prov == "gemini" and len(files) == 2 and all(abs(d - 1.0) < 0.05 for d in durs), (prov, durs)

state = {"n": 0}


def gem_flaky(url, **kw):
    state["n"] += 1
    return gem_ok if state["n"] == 1 else Resp(403, {}, text="denied")


with mock.patch.object(voice.requests, "post", side_effect=gem_flaky):
    files, durs, prov = voice.synthesize_scenes(["one two three", "four five six"], os.path.join(tmp, "v2"))
assert prov == "piper" and len(files) == 2            # صوت واحد لكل الفيديو بعد الفشل

# 5) الفصول في الوصف
scenes = script["scenes"][:]
durations = [8.0] * len(scenes)
desc = _with_chapters(script, scenes, durations)
assert "Chapters:" in desc and "\n0:00 Chapter 0" in desc
print("ALL LONG TESTS PASSED")
