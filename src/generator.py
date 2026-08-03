"""
generator.py - VideoGenerator: يربط كل مراحل التوليد:
  1. طلب سكريبت من Groq: 3 أسئلة منفصلة + عنوان/وصف/tags
  2. تحويل narration كل سؤال لصوت خاص بيه (Piper -> gTTS fallback)
  3. بناء الفيديو النهائي: 3 بلوكات × 20 ثانية + 5 ثواني Subscribe = 65 ثانية،
     بصوت حاضر طول الفيديو (narration + تكة تفكير + جينغل outro).
"""
import os
import time

from src.config import Config
from src.logger import Logger
from src.groq_integration import generate_story_with_groq
from src.tts_engine import generate_audio
from src.terminal_shorts_generator import build_terminal_short


def _build_fallback_script(topic, language):
    """سكريبت احتياطي محلي (3 أسئلة، محتوى مباشر بلا حشو) لو Groq طاح تمامًا."""
    Logger.warning("Using local fallback script (Groq unavailable)")
    base = topic[:40]
    return {
        "questions": [
            {
                "lines": ["$ " + base.lower()[:34], "> fact 1 of 3", "> see below"],
                "narration": f"Here is a precise fact about {topic}. "
                             f"Consider the options before the answer appears.",
                "quiz_question": f"Which statement about {base} is correct?",
                "quiz_options": ["Option A", "Option B", "Option C"],
                "quiz_answer_index": 0,
            },
            {
                "lines": ["$ " + base.lower()[:34], "> fact 2 of 3", "> see below"],
                "narration": f"A second specific detail about {topic} follows. "
                             f"Take a moment to think it through.",
                "quiz_question": "Which option is accurate?",
                "quiz_options": ["Option A", "Option B", "Option C"],
                "quiz_answer_index": 1,
            },
            {
                "lines": ["$ " + base.lower()[:34], "> fact 3 of 3", "> see below"],
                "narration": f"The final fact about {topic} is presented here.",
                "quiz_question": "Which option is correct?",
                "quiz_options": ["Option A", "Option B", "Option C"],
                "quiz_answer_index": 0,
            },
        ],
        "title": f"3 facts about {base} #shorts",
        "description": (
            f"Three precise facts about {topic}.\n"
            f"#shorts #facts #quiz #education #learning"
        ),
        "tags": ["shorts", "facts", "quiz", "education", "learning"],
    }


class VideoGenerator:
    def __init__(self):
        Config.ensure_dirs()

    def generate_video(self, topic: str, language: str = "en", format_type: str = "quiz"):
        """
        يرجّع dict: {video_path, title, description, tags} أو None عند الفشل.
        """
        Logger.info("=" * 60)
        Logger.info(f"🎬 Generating terminal short (3 questions): {topic} [{language}/{format_type}]")
        Logger.info("=" * 60)

        script_data = generate_story_with_groq(topic, language, format_type)
        if not script_data:
            script_data = _build_fallback_script(topic, language)

        ts = int(time.time())
        questions_with_audio = []

        for i, q in enumerate(script_data["questions"], start=1):
            narration = q["narration"]
            Logger.info(f"[Q{i}/3] Narration: {narration[:80]}...")

            audio_path = os.path.join(Config.OUTPUT_DIR, f"audio_{ts}_q{i}.wav")
            Logger.info(f"[Q{i}/3] Generating audio with TTS ({language})...")
            result_path, duration = generate_audio(narration, audio_path, language)

            if not result_path:
                Logger.error(f"[Q{i}/3] Audio generation failed completely")
                return None

            questions_with_audio.append({
                "lines": q["lines"],
                "quiz_question": q["quiz_question"],
                "quiz_options": q["quiz_options"],
                "quiz_answer_index": q["quiz_answer_index"],
                "narration_audio_path": result_path,
            })

        video_path = os.path.join(Config.OUTPUT_DIR, f"video_{ts}.mp4")

        Logger.info("Rendering terminal-style animation (3 questions + outro)...")
        try:
            build_terminal_short(questions_with_audio, video_path)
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
