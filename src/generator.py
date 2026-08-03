"""
generator.py - VideoGenerator: يربط كل مراحل التوليد:
  1. طلب سكريبت من سلسلة مزودين: Groq -> Gemini -> OpenAI -> بنك حقائق محلي
     (كل واحد فيه 3 حقائق حقيقية verified + أجوبة صحيحة حقيقية، بلا Option A/B/C)
  2. جلب خلفية بصرية اختيارية من Pexels لكل سؤال (تنويع بصري)
  3. تحويل narration كل سؤال لصوت خاص بيه (Piper -> gTTS fallback) + تصقيل صوتي
  4. بناء الفيديو النهائي: 3 بلوكات × 20 ثانية + 5 ثواني Subscribe = 65 ثانية
"""
import os
import time

from src.config import Config
from src.logger import Logger
from src.groq_integration import generate_story_with_groq
from src.gemini_integration import generate_story_with_gemini
from src.openai_integration import generate_story_with_openai
from src.local_fact_bank import pick_three_facts
from src.pexels_integration import fetch_background_image
from src.tts_engine import generate_audio
from src.terminal_shorts_generator import build_terminal_short


def _get_script(topic, format_type):
    """يجرب المزودين بالترتيب: Groq -> Gemini -> OpenAI -> بنك محلي حقيقي."""
    script = generate_story_with_groq(topic, format_type=format_type)
    if script:
        Logger.success("Script generated via Groq")
        return script

    script = generate_story_with_gemini(topic, format_type=format_type)
    if script:
        return script

    script = generate_story_with_openai(topic, format_type=format_type)
    if script:
        return script

    Logger.warning("All AI providers failed — using verified local fact bank")
    facts = pick_three_facts()
    topic_tag = "".join(c for c in topic.split()[0].lower() if c.isalnum()) or "facts"
    return {
        "questions": facts,
        "title": f"3 real facts: {topic[:60]} #shorts",
        "description": (
            f"Three verified, real facts related to {topic}.\n"
            f"#shorts #ai #{topic_tag}"
        ),
        "tags": ["shorts", "ai", "facts", "quiz", "education"],
    }


class VideoGenerator:
    def __init__(self):
        Config.ensure_dirs()

    def generate_video(self, topic: str, language: str = "en", format_type: str = "quiz"):
        """
        يرجّع dict: {video_path, title, description, tags} أو None عند الفشل.
        """
        Logger.info("=" * 60)
        Logger.info(f"🎬 Generating terminal short (3 verified facts): {topic} [{format_type}]")
        Logger.info("=" * 60)

        script_data = _get_script(topic, format_type)
        ts = int(time.time())
        questions_with_audio = []

        for i, q in enumerate(script_data["questions"], start=1):
            narration = q["narration"]
            Logger.info(f"[Q{i}/3] Narration: {narration[:80]}...")

            audio_path = os.path.join(Config.OUTPUT_DIR, f"audio_{ts}_q{i}.wav")
            Logger.info(f"[Q{i}/3] Generating audio with TTS...")
            result_path, duration = generate_audio(narration, audio_path)

            if not result_path:
                Logger.error(f"[Q{i}/3] Audio generation failed completely")
                return None

            # خلفية بصرية اختيارية من Pexels (مايوقفش الفيديو لو فشلت)
            bg_path = None
            if Config.PEXELS_API_KEY:
                search_query = q.get("quiz_question", topic)[:60]
                bg_candidate = os.path.join(Config.OUTPUT_DIR, f"bg_{ts}_q{i}.jpg")
                bg_path = fetch_background_image(search_query, bg_candidate)
                if bg_path:
                    Logger.info(f"[Q{i}/3] Background image fetched from Pexels")

            questions_with_audio.append({
                "lines": q["lines"],
                "quiz_question": q["quiz_question"],
                "quiz_options": q["quiz_options"],
                "quiz_answer_index": q["quiz_answer_index"],
                "narration_audio_path": result_path,
                "background_image_path": bg_path,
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
            "tags": script_data.get("tags", ["shorts", "ai"]),
        }
