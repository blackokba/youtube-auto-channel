"""
generator.py - VideoGenerator: يربط كل مراحل التوليد:
  1. طلب سكريبت من Groq (lines/quiz/narration/title/description/tags)
  2. تحويل narration لصوت (Piper -> gTTS fallback)
  3. بناء الفيديو النهائي بأسلوب Terminal (60 ثانية، متزامن، ألوان فاقعة)
"""
import os

from src.config import Config
from src.logger import Logger
from src.groq_integration import generate_story_with_groq
from src.tts_engine import generate_audio
from src.terminal_shorts_generator import build_terminal_short

# fallback بسيط لو Groq طاح تمامًا (بلا مفتاح أو خطأ شبكة)
_FALLBACK_SCRIPTS = {
    "en": {
        "lines": ["$ loading fact...", "> scanning history files", "> fact found ✅"],
        "quiz_options_suffix": ["True", "False", "Not sure"],
    }
}


def _build_fallback_script(topic, language):
    Logger.warning("Using local fallback script (Groq unavailable)")
    return {
        "lines": [
            "$ loading fact...",
            f"> topic: {topic[:30]}",
            "> processing data...",
            "> fact ready ✅",
        ],
        "narration": f"Here is something interesting about {topic}. "
                     f"This is a fascinating fact you probably didn't know. "
                     f"Stick around to test your knowledge with a quick quiz!",
        "quiz_question": f"Is this fact about {topic[:40]} true?",
        "quiz_options": ["Yes, true", "No, false", "Not sure"],
        "quiz_answer_index": 0,
        "title": f"🤯 Did you know? {topic[:60]}",
        "description": f"Amazing fact about {topic}. Subscribe for daily facts!",
        "tags": ["shorts", "facts", "didyouknow", "ai", "quiz"],
    }


class VideoGenerator:
    def __init__(self):
        Config.ensure_dirs()

    def generate_video(self, topic: str, language: str = "en", format_type: str = "quiz"):
        """
        يرجّع dict: {video_path, title, description, tags} أو None عند الفشل.
        """
        Logger.info("=" * 60)
        Logger.info(f"🎬 Generating terminal short: {topic} [{language}/{format_type}]")
        Logger.info("=" * 60)

        script_data = generate_story_with_groq(topic, language, format_type)
        if not script_data:
            script_data = _build_fallback_script(topic, language)

        narration = script_data["narration"]
        Logger.info(f"Narration: {narration[:100]}...")

        timestamp = os.path.basename(Config.OUTPUT_DIR)  # placeholder, replaced below
        import time
        ts = int(time.time())

        audio_path = os.path.join(Config.OUTPUT_DIR, f"audio_{ts}.wav")
        video_path = os.path.join(Config.OUTPUT_DIR, f"video_{ts}.mp4")

        Logger.info(f"Generating audio with TTS ({language})...")
        result_path, duration = generate_audio(narration, audio_path, language)
        if not result_path:
            Logger.error("Audio generation failed completely")
            return None

        Logger.info("Rendering terminal-style animation + syncing audio...")
        try:
            build_terminal_short(script_data, result_path, video_path)
        except Exception as e:
            Logger.error(f"Video rendering failed: {e}")
            return None

        if not os.path.exists(video_path):
            Logger.error("Final video file was not created")
            return None

        size_mb = os.path.getsize(video_path) / (1024 * 1024)
        Logger.success(f"Final video saved: {size_mb:.2f} MB")

        return {
            "video_path": video_path,
            "title": script_data.get("title", topic)[:100],
            "description": script_data.get("description", ""),
            "tags": script_data.get("tags", ["shorts"]),
        }
