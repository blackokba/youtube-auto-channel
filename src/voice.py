"""
voice.py - تحويل تعليق كل مشهد إلى صوت لفيديو طويل (عشرات المشاهد).

الترتيب (TTS_PROVIDER=auto): Gemini TTS (مجاني بحدود في AI Studio) ثم Piper المحلي.
قاعدة مهمة: صوت واحد طوال الفيديو. لو فشل Gemini في أي مشهد (نفاد الحصة مثلًا)
يُعاد توليد كل المشاهد بـ Piper بدل خلط صوتين في فيديو واحد.
"""
import base64
import os
import re
import subprocess
import time

import requests

from src.config import Config
from src.logger import Logger
from src.models import gemini_tts_discover, gemini_tts_model, set_gemini_tts_model
from src.tts_engine import AUDIO_SR, _get_duration, generate_audio

MAX_GEMINI_SECONDS = 45 * 60        # لا ننتظر Gemini أكثر من هذا الوقت الإجمالي


class GeminiTTSError(Exception):
    pass


def _gemini_once(text, out_wav, _tried=None):
    _tried = _tried if _tried is not None else set()
    model = gemini_tts_model()
    url = (f"https://generativelanguage.googleapis.com/v1beta/models/{model}"
           f":generateContent?key={Config.GEMINI_API_KEY}")
    payload = {
        "contents": [{"parts": [{"text": text}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": Config.GEMINI_TTS_VOICE}}},
        },
    }
    resp = requests.post(url, json=payload, timeout=120)
    if resp.status_code == 404:                       # النموذج أُوقف/غير متاح: نكتشف بديلًا ونعيد
        _tried.add(model)
        nxt = gemini_tts_discover(exclude=_tried)
        if nxt:
            Logger.warning(f"Gemini TTS model '{model}' not found - switching to '{nxt}'")
            set_gemini_tts_model(nxt)
            return _gemini_once(text, out_wav, _tried)
    if resp.status_code == 429:
        raise GeminiTTSError("rate-limited")
    if resp.status_code in (400, 401, 403, 404):
        raise GeminiTTSError(f"HTTP {resp.status_code}: {resp.text[:160]}")
    resp.raise_for_status()
    part = resp.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
    m = re.search(r"rate=(\d+)", part.get("mimeType", ""))
    rate = int(m.group(1)) if m else 24000
    raw = out_wav + ".pcm"
    with open(raw, "wb") as f:
        f.write(base64.b64decode(part["data"]))
    try:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(rate), "-ac", "1",
                        "-i", raw, "-ar", str(AUDIO_SR), out_wav], check=True, capture_output=True)
    finally:
        try:
            os.remove(raw)
        except OSError:
            pass
    return out_wav


def _gemini_scene(text, out_wav):
    """يحاول مع انتظار تدريجي عند حد الطلبات. يرمي GeminiTTSError عند الفشل النهائي."""
    for attempt, wait in enumerate((0, 25, 60), start=1):
        if wait:
            time.sleep(wait)
        try:
            return _gemini_once(text, out_wav)
        except GeminiTTSError as e:
            if "rate-limited" not in str(e) or attempt == 3:
                raise
            Logger.warning(f"Gemini TTS rate limit - waiting {wait or 25}s (attempt {attempt}/3)")
        except Exception as e:
            if attempt == 3:
                raise GeminiTTSError(str(e))
    raise GeminiTTSError("failed")


def _synth_gemini(narrations, workdir):
    start = time.time()
    files = []
    for i, text in enumerate(narrations):
        if time.time() - start > MAX_GEMINI_SECONDS:
            raise GeminiTTSError("time budget exceeded")
        out = os.path.join(workdir, f"v_{i:04d}.wav")
        _gemini_scene(text, out)
        files.append(out)
        if (i + 1) % 10 == 0:
            Logger.info(f"Gemini TTS: {i + 1}/{len(narrations)} scenes")
        time.sleep(Config.GEMINI_TTS_PAUSE)
    return files


def _synth_piper(narrations, workdir):
    files = []
    for i, text in enumerate(narrations):
        out = os.path.join(workdir, f"v_{i:04d}.wav")
        path, _ = generate_audio(text, out)
        if not path:
            raise RuntimeError(f"voice generation failed for scene {i + 1}")
        files.append(path)
        if (i + 1) % 20 == 0:
            Logger.info(f"Local TTS: {i + 1}/{len(narrations)} scenes")
    return files


def synthesize_scenes(narrations, workdir):
    """
    يرجّع (ملفات الصوت، مدة كل ملف بالثواني، اسم المزود المستعمل) أو (None, None, None) عند الفشل.
    """
    os.makedirs(workdir, exist_ok=True)
    order = {"gemini": ["gemini"], "piper": ["piper"]}.get(Config.TTS_PROVIDER, ["gemini", "piper"])
    if "gemini" in order and not Config.GEMINI_API_KEY:
        order.remove("gemini")
        if not order:
            order = ["piper"]

    for provider in order:
        try:
            Logger.info(f"Generating voice with {provider} ({len(narrations)} scenes)")
            files = _synth_gemini(narrations, workdir) if provider == "gemini" else _synth_piper(narrations, workdir)
            return files, [_get_duration(f) for f in files], provider
        except Exception as e:
            Logger.warning(f"Voice provider '{provider}' failed: {e}")
    Logger.error("All voice providers failed")
    return None, None, None
