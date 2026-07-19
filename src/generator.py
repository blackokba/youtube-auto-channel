import os
import random
import re
import requests
import asyncio
import edge_tts
from moviepy.editor import (
    ImageClip, concatenate_videoclips,
    ColorClip, AudioFileClip
)
from PIL import Image, ImageDraw, ImageFont
from gtts import gTTS

from .config import Config
from .logger import Logger
from .gemini_integration import generate_story_with_gemini
from .content_types import (
    generate_quiz_content, generate_wyr_content, generate_ranking_content,
    generate_text_message_content, generate_news_content, generate_epic_quiz_content,
)
from .visual_formats import (
    render_quiz_frames, render_wyr_frames, render_ranking_frames,
    render_text_message_frames, render_news_frames, render_epic_quiz_frames,
)

Config.ensure_dirs()

OUTPUT_DIR = Config.OUTPUT_DIR

VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
FPS = 24

# Per-language config for a truly multi-language channel. Previously the
# whole pipeline was hardcoded to Arabic (fixed edge-tts voice, fixed gTTS
# lang, Arabic-only fallback story and hashtags).
EDGE_VOICES = {
    "ar": "ar-SA-HamedNeural",
    "en": "en-US-GuyNeural",
    "fr": "fr-FR-HenriNeural",
    "es": "es-ES-AlvaroNeural",
    "de": "de-DE-ConradNeural",
    "pt": "pt-BR-AntonioNeural",
    "it": "it-IT-DiegoNeural",
    "ja": "ja-JP-KeitaNeural",
    "zh": "zh-CN-YunxiNeural",
}

GTTS_LANG_CODES = {
    "zh": "zh-CN",
}  # everything else uses the language code as-is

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
        self.pexels_api_key = Config.PEXELS_API_KEY
        Logger.info("Video Generator initialized")

    # ------------------------------------------------------------------ #
    # Story generation
    # ------------------------------------------------------------------ #
    def generate_story(self, topic, language="ar"):
        """Generate the narration script for a topic in the given language.

        Tries Gemini first (if configured), then a small set of built-in
        Arabic stories (for exact-match legacy topics), then a per-language
        templated fallback so every supported language still gets a
        sensible script even with no API keys configured.
        """
        ai_story = generate_story_with_gemini(topic, language)
        if ai_story:
            Logger.info("Story generated with Gemini")
            return ai_story

        if language == "ar":
            stories = {
                "حقيقة غريبة عن جسم الإنسان": "هل تعلم أن جسم الإنسان يحتوي على 206 عظام؟ لكن الأطفال يولدون بـ 300 عظمة تنصهر تدريجياً مع النمو. كل يوم يموت حوالي 30 مليار خلية في جسدك وتُستبدل بخلايا جديدة. دماغك يزن حوالي 1.4 كيلوغرام فقط لكنه يستهلك 20% من طاقة الجسد. معدل ضربات قلبك يتغير تبعاً لموسيقى تستمع إليها. أذناك وأنفك يستمران في النمو طوال حياتك!",

                "حادثة غامضة لم تُحل حتى الآن": "في عام 1872، اختفت سفينة ماري سيليست في المحيط الأطلسي دون أي سبب واضح. عُثر على السفينة طافية بدون أي شخص على متنها. جميع حاجياتهم وأموالهم كانت موجودة. لم يُعرف أين ذهب الطاقم. اختفوا دون أن يتركوا أي أثر. تبقى هذه الحادثة لغزاً يحير العلماء والمؤرخين حتى يومنا هذا.",

                "حيوان نادر له قدرات خارقة": "الأخطبوط لديه ثلاثة قلوب ودم أزرق اللون. يمكنه تغيير لونه وشكله في ثوان معدودة. لديه 8 أذرع تحتوي على آلاف الماصات التي يمكنها شم الروائح والتذوق. يمكن للأخطبوط الهروب من زجاجة مغلقة بتمامها. دماغه موزع في أذرعه وليس في الرأس فقط. يستطيع حل الألغاز المعقدة والتعلم من الأخطاء.",
            }
            for key, value in stories.items():
                if key in topic or topic in key:
                    return value

        template = FALLBACK_TEMPLATES.get(language, FALLBACK_TEMPLATES["en"])
        return template.format(topic=topic)

    # ------------------------------------------------------------------ #
    # Audio
    # ------------------------------------------------------------------ #
    async def generate_audio_edge(self, text, path, language="ar"):
        """Generate audio using Edge-TTS"""
        try:
            voice = EDGE_VOICES.get(language, EDGE_VOICES["en"])
            Logger.info(f"Generating voice with Edge-TTS ({voice})...")
            communicate = edge_tts.Communicate(text, voice)
            await communicate.save(path)

            if os.path.exists(path) and os.path.getsize(path) > 1024:
                Logger.success("Voice generated (Edge-TTS)")
                return True
        except Exception as e:
            Logger.warning(f"Edge-TTS failed: {e}")
        return False

    def generate_audio_gtts(self, text, path, language="ar"):
        """Generate audio using gTTS"""
        try:
            gtts_lang = GTTS_LANG_CODES.get(language, language)
            Logger.info(f"Generating audio with gTTS ({gtts_lang})...")
            tts = gTTS(text=text, lang=gtts_lang, slow=False)
            tts.save(path)

            if os.path.exists(path) and os.path.getsize(path) > 1024:
                Logger.success("Audio generated (gTTS)")
                return True
        except Exception as e:
            Logger.error(f"gTTS failed: {e}")
        return False

    def generate_audio(self, text, path, language="ar"):
        """Generate audio, preferring Edge-TTS and falling back to gTTS"""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            if loop.run_until_complete(self.generate_audio_edge(text, path, language)):
                return True
        finally:
            loop.close()

        return self.generate_audio_gtts(text, path, language)

    # ------------------------------------------------------------------ #
    # Images
    # ------------------------------------------------------------------ #
    def search_pexels(self, query, per_page=8):
        """Search images from Pexels"""
        if not self.pexels_api_key:
            return []

        try:
            url = "https://api.pexels.com/v1/search"
            headers = {"Authorization": self.pexels_api_key}
            params = {"query": query, "per_page": per_page, "orientation": "portrait"}

            response = requests.get(url, headers=headers, params=params, timeout=20)
            if response.status_code == 200:
                return response.json().get("photos", [])
            else:
                Logger.warning(f"Pexels search returned HTTP {response.status_code}")
        except Exception as e:
            Logger.warning(f"Pexels search failed: {e}")

        return []

    def download_image(self, url, path):
        """Download image"""
        try:
            response = requests.get(url, timeout=30)
            if response.status_code == 200:
                with open(path, 'wb') as f:
                    f.write(response.content)
                return True
        except Exception:
            pass
        return False

    def download_backdrop_photo(self, topic):
        """Download a single Pexels photo to use as a backdrop (news format)."""
        photos = self.search_pexels(topic, per_page=3)
        if not photos:
            return None
        url = photos[0].get("src", {}).get("large")
        if not url:
            return None
        path = f"{OUTPUT_DIR}/news_backdrop.jpg"
        return path if self.download_image(url, path) else None

    def create_background(self, text, color, output_path):
        """Create colored background"""
        img = Image.new('RGB', (VIDEO_WIDTH, VIDEO_HEIGHT), color=color)
        draw = ImageDraw.Draw(img)

        for _ in range(4):
            x = random.randint(100, VIDEO_WIDTH - 100)
            y = random.randint(100, VIDEO_HEIGHT - 100)
            r = random.randint(100, 400)
            draw.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, 30))

        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 60)
        except Exception:
            font = ImageFont.load_default()

        words = text.split()
        lines = []
        current = []
        for w in words:
            current.append(w)
            if len(' '.join(current)) > 10:
                lines.append(' '.join(current))
                current = []
        if current:
            lines.append(' '.join(current))

        y_pos = (VIDEO_HEIGHT - len(lines) * 80) // 2
        for line in lines:
            try:
                bbox = draw.textbbox((0, 0), line, font=font)
                text_width = bbox[2] - bbox[0]
                x_pos = (VIDEO_WIDTH - text_width) // 2
            except Exception:
                x_pos = 100

            draw.text((x_pos + 3, y_pos + 3), line, fill=(0, 0, 0), font=font)
            draw.text((x_pos, y_pos), line, fill=(255, 255, 255), font=font)
            y_pos += 80

        img.save(output_path, 'JPEG', quality=90)
        return output_path

    def generate_images(self, topic, num_images=4):
        """Generate images, searching Pexels ONCE and reusing the result set
        (previously this searched once per image, wasting API quota)."""
        image_paths = []
        colors = [
            (41, 128, 185), (231, 76, 60), (46, 204, 113),
            (155, 89, 182), (241, 196, 15), (230, 126, 34),
            (52, 152, 219), (26, 188, 156)
        ]

        parts = self.split_text(topic, num_images)
        photos = self.search_pexels(topic, per_page=max(num_images, 5))

        for i in range(num_images):
            img_path = f"{OUTPUT_DIR}/img_{i}.jpg"
            success = False

            if photos and i < len(photos):
                photo = photos[i]
                url = photo.get("src", {}).get("large")
                if url and self.download_image(url, img_path):
                    try:
                        img = Image.open(img_path)
                        img = img.resize((VIDEO_WIDTH, VIDEO_HEIGHT), Image.Resampling.LANCZOS)
                        img.save(img_path, 'JPEG', quality=85)
                        image_paths.append(img_path)
                        Logger.success(f"Image {i + 1} sourced from Pexels")
                        success = True
                    except Exception:
                        pass

            if not success:
                Logger.info(f"Creating generated background {i + 1}")
                color = colors[i % len(colors)]
                text = parts[i] if i < len(parts) else topic
                self.create_background(text, color, img_path)
                image_paths.append(img_path)
                Logger.success(f"Background {i + 1} created")

        return image_paths

    def split_text(self, text, n=4):
        """Split text"""
        sentences = re.split(r'[.?!]\s*', text)
        sentences = [s.strip() for s in sentences if len(s.strip()) > 5]

        while len(sentences) < n:
            sentences.append(sentences[0] if sentences else text)

        parts = []
        per = max(1, len(sentences) // n)
        for i in range(n):
            start = i * per
            end = (i + 1) * per if i < n - 1 else len(sentences)
            parts.append('. '.join(sentences[start:end]) or sentences[0])

        return parts

    # ------------------------------------------------------------------ #
    # Video assembly
    # ------------------------------------------------------------------ #
    def create_clip(self, image_path, duration):
        """Create video clip"""
        try:
            img = Image.open(image_path)
            img = img.resize((VIDEO_WIDTH, VIDEO_HEIGHT), Image.Resampling.LANCZOS)
            temp = image_path.replace('.jpg', '_r.jpg')
            img.save(temp, 'JPEG', quality=85)
            return ImageClip(temp).set_duration(duration)
        except Exception:
            return ColorClip(size=(VIDEO_WIDTH, VIDEO_HEIGHT), color=(0, 0, 0), duration=duration)

    def build_video(self, image_paths, audio_path, output_path):
        """Build video"""
        try:
            Logger.info("Building video...")

            if not image_paths:
                return False

            target_duration = Config.VIDEO_DURATION
            audio = None
            if os.path.exists(audio_path) and os.path.getsize(audio_path) > 1024:
                try:
                    audio = AudioFileClip(audio_path)
                    total_duration = audio.duration
                    Logger.info(f"Audio duration: {total_duration:.2f}s")
                except Exception:
                    total_duration = target_duration
            else:
                total_duration = target_duration
                Logger.warning("Audio not found, using default duration")

            if total_duration < 15:
                total_duration = target_duration

            per_image = max(5, total_duration / len(image_paths))

            clips = [self.create_clip(path, per_image) for path in image_paths]

            if not clips:
                return False

            video = concatenate_videoclips(clips, method="compose")

            if audio:
                if audio.duration > video.duration:
                    audio = audio.subclip(0, video.duration)
                elif audio.duration < video.duration:
                    from moviepy.audio.AudioClip import concatenate_audioclips
                    repeats = int(video.duration / audio.duration) + 1
                    audio = concatenate_audioclips([audio] * repeats)
                    audio = audio.subclip(0, video.duration)
                video = video.set_audio(audio)

            quality = Config.quality_settings()
            Logger.info(f"Saving video (quality={Config.VIDEO_QUALITY})...")
            video.write_videofile(
                output_path,
                fps=FPS,
                codec="libx264",
                audio_codec="aac" if audio else None,
                bitrate=quality["bitrate"],
                threads=2,
                preset=quality["preset"],
                verbose=False,
                logger=None
            )

            if os.path.exists(output_path) and os.path.getsize(output_path) > 1024:
                size = os.path.getsize(output_path) / (1024 * 1024)
                Logger.success(f"Video saved: {size:.2f} MB")
                return True

            return False

        except Exception as e:
            Logger.error(f"Error building video: {e}")
            return False

    def generate_video(self, topic, language="ar", format_type="facts"):
        """Generate a complete video in the given language and format.

        Supported formats: facts (default), quiz, would_you_rather,
        ranking, text_message, news, epic_quiz. Each format has its own AI
        content generator and visual renderer; audio (TTS) and final video
        assembly are shared across all of them.
        """
        try:
            Logger.info(f"Generating content for: {topic} [{language}/{format_type}]")

            if format_type == "quiz":
                content = generate_quiz_content(topic, language)
                narration = content["narration"]
                image_paths = render_quiz_frames(content)

            elif format_type == "epic_quiz":
                content = generate_epic_quiz_content(topic, language)
                narration = content["narration"]
                image_paths = render_epic_quiz_frames(content, language)

            elif format_type == "would_you_rather":
                content = generate_wyr_content(topic, language)
                narration = content["narration"]
                image_paths = render_wyr_frames(content)

            elif format_type == "ranking":
                content = generate_ranking_content(topic, language)
                narration = content["narration"]
                image_paths = render_ranking_frames(content)

            elif format_type == "text_message":
                content = generate_text_message_content(topic, language)
                narration = content["narration"]
                image_paths = render_text_message_frames(content)

            elif format_type == "news":
                content = generate_news_content(topic, language)
                narration = content["narration"]
                photo_path = self.download_backdrop_photo(topic)
                image_paths = render_news_frames(content, photo_path)

            else:
                format_type = "facts"
                narration = self.generate_story(topic, language)
                image_paths = self.generate_images(topic, 4)

            Logger.info(f"Narration: {narration[:80]}...")

            audio_path = f"{OUTPUT_DIR}/voice.mp3"
            self.generate_audio(narration, audio_path, language)

            Logger.info(f"Generated {len(image_paths)} visual frames")

            if not image_paths:
                return None

            video_path = f"{OUTPUT_DIR}/final_video.mp4"
            success = self.build_video(image_paths, audio_path, video_path)

            if success:
                lang_tags = HASHTAGS.get(language, HASHTAGS["en"])
                format_tags = FORMAT_HASHTAGS.get(format_type, "")
                title_prefix = FORMAT_TITLE_PREFIX.get(format_type, "")

                return {
                    "video_path": video_path,
                    "title": f"{title_prefix}#shorts {topic}"[:95],
                    "description": (narration + "\n\n" + lang_tags + " " + format_tags).strip(),
                    "language": language,
                    "format": format_type,
                }

            return None

        except Exception as e:
            Logger.error(f"Error generating video: {e}")
            return None
