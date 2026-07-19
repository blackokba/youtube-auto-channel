import os
import random
import re

from moviepy.editor import (
    VideoFileClip, AudioFileClip, concatenate_audioclips
)
from PIL import Image, ImageDraw, ImageFont

from .config import Config
from .logger import Logger
from .groq_integration import generate_story_with_groq
from .content_types import (
    generate_quiz_content, generate_wyr_content, generate_ranking_content,
    generate_text_message_content, generate_news_content, generate_epic_quiz_content,
)
from .animator import VideoAnimator
from .tts_engine import generate_audio

Config.ensure_dirs()

OUTPUT_DIR = Config.OUTPUT_DIR

VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
FPS = 30

# Per-language config
HASHTAGS = {
    "ar": "#shorts #حقائق #معلومات",
    "en": "#shorts #facts #didyouknow",
    "fr": "#shorts #faits #savaistu",
    "es": "#shorts #datos #sabiasque",
    "de": "#shorts #fakten #wusstestduschon",
    "pt": "#shorts #fatos #vocesabia",
    "it": "#shorts #fatti #losapevi",
    "ja": "#shorts #豆知識",
    "zh": "#shorts #冷知识",
}

FALLBACK_TEMPLATES = {
    "ar": "هل تعلم أن {topic}؟ هذه حقيقة مذهلة تستحق الاكتشاف. تابع الفيديو لتعرف المزيد من التفاصيل المثيرة حول هذا الموضوع الرائع.",
    "en": "Did you know that {topic}? This is an amazing fact worth discovering. Watch till the end to learn more fascinating details about this incredible topic.",
    "fr": "Saviez-vous que {topic} ? C'est un fait incroyable a decouvrir. Regardez jusqu'a la fin pour en savoir plus sur ce sujet fascinant.",
    "es": "¿Sabias que {topic}? Este es un hecho increible que vale la pena descubrir. Sigue viendo para conocer mas detalles fascinantes sobre este tema.",
    "de": "Wusstest du, dass {topic}? Das ist eine erstaunliche Tatsache. Schau bis zum Ende, um mehr faszinierende Details zu erfahren.",
    "pt": "Voce sabia que {topic}? Este e um fato incrivel que vale a pena descobrir. Continue assistindo para saber mais.",
    "it": "Sapevi che {topic}? Questo e un fatto sorprendente da scoprire. Continua a guardare per saperne di piu.",
}

FORMAT_HASHTAGS = {
    "facts": "",
    "quiz": "#quiz #quiztime #trivia",
    "would_you_rather": "#wouldyourather #wyr",
    "ranking": "#top5 #ranking #countdown",
    "text_message": "#storytime #texts",
    "news": "#news #breakingnews",
    "epic_quiz": "#quiz #quiztime #challenge #ultimatequiz",
}

FORMAT_TITLE_PREFIX = {
    "facts": "",
    "quiz": "🧠 QUIZ: ",
    "would_you_rather": "🤔 Would You Rather: ",
    "ranking": "🏆 ",
    "text_message": "💬 ",
    "news": "🚨 ",
    "epic_quiz": "🏆 ULTIMATE QUIZ: ",
}


class VideoGenerator:
    def __init__(self):
        Logger.info("Video Generator initialized (Open Source Stack)")

    # ------------------------------------------------------------------ #
    # Story generation (Groq)
    # ------------------------------------------------------------------ #
    def generate_story(self, topic, language="en"):
        """Generate narration script via Groq, fallback to templates."""
        ai_story = generate_story_with_groq(topic, language)
        if ai_story:
            Logger.info("Story generated with Groq")
            return ai_story

        if language == "ar":
            stories = {
                "حقيقة غريبة عن جسم الإنسان": "هل تعلم أن جسم الإنسان يحتوي على 206 عظام؟ لكن الأطفال يولدون بـ 300 عظمة تنصهر تدريجياً مع النمو. كل يوم يموت حوالي 30 مليار خلية في جسدك وتُستبدل بخلايا جديدة. دماغك يزن حوالي 1.4 كيلوغرام فقط لكنه يستهلك 20% من طاقة الجسد.",
                "حادثة غامضة لم تُحل حتى الآن": "في عام 1872، اختفت سفينة ماري سيليست في المحيط الأطلسي دون أي سبب واضح. عُثر على السفينة طافية بدون أي شخص على متنها. جميع حاجياتهم وأموالهم كانت موجودة. لم يُعرف أين ذهب الطاقم.",
            }
            for key, value in stories.items():
                if key in topic or topic in key:
                    return value

        template = FALLBACK_TEMPLATES.get(language, FALLBACK_TEMPLATES["en"])
        return template.format(topic=topic)

    # ------------------------------------------------------------------ #
    # Audio (Piper TTS - 100% open source)
    # ------------------------------------------------------------------ #
    def generate_audio(self, text, path, language="en"):
        """Generate audio using Piper TTS (offline, free)."""
        Logger.info(f"Generating audio with Piper TTS ({language})...")
        result = generate_audio(text, path, language)
        if result:
            Logger.success("Audio generated (Piper TTS)")
            return result
        Logger.error("Audio generation failed")
        return None

    # ------------------------------------------------------------------ #
    # Video assembly (Animation 2D + Audio)
    # ------------------------------------------------------------------ #
    def mix_audio_video(self, video_path, audio_path, output_path):
        """Mix animation video with TTS audio using MoviePy."""
        try:
            Logger.info("Mixing audio and video...")

            video = VideoFileClip(video_path)

            if not os.path.exists(audio_path) or os.path.getsize(audio_path) < 1024:
                Logger.warning("Audio not found, using video without audio")
                video.write_videofile(
                    output_path,
                    fps=FPS,
                    codec="libx264",
                    bitrate="3000k",
                    threads=2,
                    preset="fast",
                    verbose=False,
                    logger=None
                )
                video.close()
                return True

            audio = AudioFileClip(audio_path)

            # Ajuster l'audio à la durée de la vidéo
            if audio.duration > video.duration:
                audio = audio.subclip(0, video.duration)
            elif audio.duration < video.duration:
                # Répéter l'audio si trop court
                repeats = int(video.duration / audio.duration) + 1
                audio = concatenate_audioclips([audio] * repeats)
                audio = audio.subclip(0, video.duration)

            final_video = video.set_audio(audio)

            quality = Config.quality_settings()
            final_video.write_videofile(
                output_path,
                fps=FPS,
                codec="libx264",
                audio_codec="aac",
                bitrate=quality["bitrate"],
                threads=2,
                preset=quality["preset"],
                verbose=False,
                logger=None
            )

            video.close()
            audio.close()
            final_video.close()

            if os.path.exists(output_path) and os.path.getsize(output_path) > 1024:
                size = os.path.getsize(output_path) / (1024 * 1024)
                Logger.success(f"Final video saved: {size:.2f} MB")
                return True

            return False

        except Exception as e:
            Logger.error(f"Error mixing audio/video: {e}")
            return False

    # ------------------------------------------------------------------ #
    # Main video generation
    # ------------------------------------------------------------------ #
    def generate_video(self, topic, language="en", format_type="facts"):
        """Generate a complete animated video in the given language and format.

        Uses Manim for 2D motion graphics animation + Piper TTS for voice.
        """
        try:
            Logger.info("=" * 60)
            Logger.info(f"🎬 Generating animated video: {topic} [{language}/{format_type}]")
            Logger.info("=" * 60)

            # 1. Generate content based on format
            if format_type == "quiz":
                content = generate_quiz_content(topic, language)
                narration = content["narration"]
            elif format_type == "epic_quiz":
                content = generate_epic_quiz_content(topic, language)
                narration = content["narration"]
            elif format_type == "would_you_rather":
                content = generate_wyr_content(topic, language)
                narration = content["narration"]
            elif format_type == "ranking":
                content = generate_ranking_content(topic, language)
                narration = content["narration"]
            elif format_type == "text_message":
                content = generate_text_message_content(topic, language)
                narration = content["narration"]
            elif format_type == "news":
                content = generate_news_content(topic, language)
                narration = content["narration"]
            else:
                format_type = "facts"
                narration = self.generate_story(topic, language)
                content = {
                    "title": topic,
                    "facts": [narration],
                    "narration": narration
                }

            Logger.info(f"Narration: {narration[:80]}...")

            # 2. Generate 2D animation with Manim
            Logger.info("Rendering 2D motion graphics animation...")
            anim_path = os.path.join(OUTPUT_DIR, "animation.mp4")
            anim_result = VideoAnimator.create_animation(
                format_type, content, language, anim_path
            )

            if not anim_result or not os.path.exists(anim_result):
                Logger.error("Animation rendering failed")
                return None

            # 3. Generate TTS audio
            audio_path = os.path.join(OUTPUT_DIR, "voice.wav")
            audio_result = self.generate_audio(narration, audio_path, language)

            # 4. Mix animation + audio
            final_path = os.path.join(OUTPUT_DIR, "final_video.mp4")
            success = self.mix_audio_video(anim_result, audio_result, final_path)

            if success:
                lang_tags = HASHTAGS.get(language, HASHTAGS["en"])
                format_tags = FORMAT_HASHTAGS.get(format_type, "")
                title_prefix = FORMAT_TITLE_PREFIX.get(format_type, "")

                tag_words = [t.lstrip("#") for t in (lang_tags + " " + format_tags).split() if t.lstrip("#")]
                tags = list(dict.fromkeys(tag_words + [topic]))[:15]

                return {
                    "video_path": final_path,
                    "title": f"{title_prefix}#shorts {topic}"[:95],
                    "description": (narration + "\n\n" + lang_tags + " " + format_tags).strip(),
                    "language": language,
                    "format": format_type,
                    "tags": tags,
                }

            return None

        except Exception as e:
            Logger.error(f"Error generating video: {e}")
            import traceback
            traceback.print_exc()
            return None
