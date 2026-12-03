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

from src import stickman_engine
from src.audio_utils import LEAD_SECONDS, build_voice_track, mix_music, pick_music
from src.config import Config
from src.logger import Logger
from src.groq_integration import generate_story_with_groq, generate_stickman_with_groq
from src.gemini_integration import generate_story_with_gemini, generate_stickman_with_gemini
from src.openai_integration import generate_story_with_openai, generate_stickman_with_openai
from src.stickman_bank import pick_story
from src import stickman_wide
from src.images import attach_images
from src.long_script import bank_compilation, write_long_script
from src.voice import synthesize_scenes
from src.local_fact_bank import pick_three_facts
from src.pexels_integration import fetch_background_image
from src.tts_engine import generate_audio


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


LONG_OUTRO = {
    "narration": "That is all for today. If you learned something new, subscribe, and see you in the next video.",
    "chars": [{"pose": "wave"}],
    "title": "THANKS FOR|WATCHING!",
    "icons": ["heart"],
    "theme": "outdoor",
}


def _fmt_time(sec):
    sec = int(sec)
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def _with_chapters(script, scenes, durations):
    """يضيف فصولًا (Chapters) للوصف: أول فصل 0:00 وكل فصل ≥ 10 ثوانٍ، وهو شرط يوتيوب."""
    chapters, t, last = [], 0.0, -99
    for sc, d in zip(scenes, durations):
        if sc.get("section_start"):
            name = script["sections"][sc["section"]]["heading"].strip().title()
            if not chapters or t - last >= 10:
                chapters.append((t if chapters else 0.0, name))
                last = t
        t += d
    desc = script.get("description", "").strip()
    if len(chapters) >= 3:
        desc += "\n\nChapters:\n" + "\n".join(f"{_fmt_time(c[0])} {c[1]}" for c in chapters)
    if "#" not in desc:
        desc += "\n\n#explained #facts #stickman"
    return desc[:4900]


OUTRO_SCENE = {
    "narration": "Follow for more fun facts.",
    "chars": [{"pose": "wave"}],
    "title": "FOLLOW FOR MORE|FUN FACTS",
    "icons": ["heart"],
}


def _get_stickman_script(topic, format_type, force_bank=False):
    """يجرب المزودين بالترتيب: Groq -> Gemini -> OpenAI -> قصة جاهزة محلية."""
    if not force_bank:
        for name, fn in (("Groq", generate_stickman_with_groq),
                         ("Gemini", generate_stickman_with_gemini),
                         ("OpenAI", generate_stickman_with_openai)):
            script = fn(topic, format_type)
            if script:
                Logger.success(f"Stickman script generated via {name}")
                return script
        Logger.warning("All AI providers failed - trying a built-in story that was not used before")
        used = _load_used_stories()
        story = pick_story(topic, avoid=used)
        if story is None:
            Logger.error("All built-in stories were already published - skipping instead of repeating a video")
            return None
        _save_used_story(story["title"])
        return story
    return pick_story(topic)


def _used_stories_path():
    return os.path.join(Config.DATA_DIR if hasattr(Config, "DATA_DIR") else "data", "used_stories.json")


def _load_used_stories():
    import json
    try:
        with open(_used_stories_path(), "r", encoding="utf-8") as f:
            return list(json.load(f))
    except Exception:
        return []


def _save_used_story(title):
    import json
    path = _used_stories_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    used = _load_used_stories()
    if title not in used:
        used.append(title)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(used, f, ensure_ascii=False, indent=2)


class VideoGenerator:
    def __init__(self):
        Config.ensure_dirs()

    def generate_video(self, topic: str, language: str = "en", format_type: str = None,
                       force_bank: bool = False):
        """
        يرجّع dict: {video_path, title, description, tags} أو None عند الفشل.
        """
        if Config.VIDEO_STYLE == "terminal":
            return self._generate_terminal(topic, language, format_type or "quiz")
        if Config.VIDEO_STYLE == "stickman_long":
            return self._generate_long(topic, format_type or "deep_dive", force_bank)
        return self._generate_stickman(topic, format_type or "explainer", force_bank)

    # ------------------------------------------------------------ فيديو طويل 16:9
    def _generate_long(self, topic, format_type, force_bank=False):
        t_start = time.time()
        Logger.info("=" * 60)
        Logger.info(f"🎬 Generating LONG stickman video: {topic} [{format_type}]")
        Logger.info("=" * 60)

        script = bank_compilation() if force_bank else write_long_script(topic, format_type)
        if not script:
            Logger.error("Long script generation failed - not publishing a low-quality fallback")
            return None

        ts = int(time.time())
        work = os.path.join(Config.OUTPUT_DIR, f"work_{ts}")
        os.makedirs(work, exist_ok=True)
        scenes = list(script["scenes"]) + [dict(LONG_OUTRO)]
        fps = Config.WIDE_FPS

        try:
            n_img = attach_images(script, os.path.join(work, "img"))
            thumb_bg = next((s.get("bg_image_path") for s in scenes if s.get("bg_image_path")), None)

            files, raw, provider = synthesize_scenes([s["narration"] for s in scenes], os.path.join(work, "voice"))
            if not files:
                return None
            durations = [stickman_wide.quantize(max(Config.MIN_SCENE_SECONDS, d + LEAD_SECONDS + Config.SCENE_PAD_SECONDS), fps)
                         for d in raw]
            total = sum(durations)
            Logger.info(f"Total video length: {total / 60:.1f} min across {len(scenes)} scenes "
                        f"(voice: {provider}, images: {n_img})")

            voice = os.path.join(work, "voice_track.wav")
            build_voice_track(files, durations, voice)
            final_audio = voice
            music = pick_music(Config.MUSIC_DIR)
            if music:
                Logger.info(f"Mixing background music: {os.path.basename(music)}")
                final_audio = mix_music(voice, music, os.path.join(work, "mix.wav"), total, Config.MUSIC_VOLUME)

            video_path = os.path.join(Config.OUTPUT_DIR, f"video_{ts}.mp4")
            Logger.info(f"Rendering {Config.WIDE_WIDTH}px @ {fps}fps ...")
            step = max(1, len(scenes) // 10)
            frames = stickman_wide.render_wide(
                scenes, durations, video_path, final_audio, width=Config.WIDE_WIDTH, fps=fps,
                default_theme=script.get("theme", "light"), workers=Config.RENDER_WORKERS or None,
                progress=lambda k, n: Logger.info(f"Rendered scenes {k}/{n}") if k % step == 0 or k == n else None)
            Logger.info(f"Rendered {frames} frames in {(time.time() - t_start) / 60:.1f} min total")

            thumb = os.path.join(Config.OUTPUT_DIR, f"thumb_{ts}.jpg")
            try:
                stickman_wide.make_thumbnail(script["title"], thumb,
                                             theme=scenes[1].get("theme") or "outdoor", bg_image_path=thumb_bg)
            except Exception as e:
                Logger.warning(f"Thumbnail failed: {e}")
                thumb = None
        except Exception as e:
            import traceback
            Logger.error(f"Long video generation failed: {type(e).__name__}: {e}\n{traceback.format_exc(limit=8)}")
            return None
        finally:
            import shutil
            shutil.rmtree(work, ignore_errors=True)

        if not os.path.exists(video_path):
            return None
        Logger.success(f"Final video saved: {os.path.getsize(video_path) / (1024 * 1024):.1f} MB")
        return {
            "video_path": video_path,
            "title": script["title"][:100],
            "description": _with_chapters(script, scenes, durations),
            "tags": script["tags"],
            "thumbnail_path": thumb,
            "is_short": False,
        }

    # ------------------------------------------------------------ stickman (قصير 9:16)
    def _generate_stickman(self, topic, format_type, force_bank=False):
        Logger.info("=" * 60)
        Logger.info(f"🎬 Generating stickman short: {topic} [{format_type}]")
        Logger.info("=" * 60)

        script = _get_stickman_script(topic, format_type, force_bank)
        if not script:
            return None
        scenes = list(script["scenes"]) + [dict(OUTRO_SCENE)]
        ts = int(time.time())
        temp_files = []

        try:
            audio_files, durations = [], []
            for i, scene in enumerate(scenes, start=1):
                Logger.info(f"[{i}/{len(scenes)}] {scene['narration'][:70]}...")
                path = os.path.join(Config.OUTPUT_DIR, f"audio_{ts}_s{i}.wav")
                temp_files.append(path)
                result, dur = generate_audio(scene["narration"], path)
                if not result:
                    Logger.error(f"[{i}/{len(scenes)}] Audio generation failed completely")
                    return None
                audio_files.append(result)
                length = dur + LEAD_SECONDS + Config.SCENE_PAD_SECONDS
                durations.append(stickman_engine.quantize(max(Config.MIN_SCENE_SECONDS, length)))

            total = sum(durations)
            Logger.info(f"Total video length: {total:.1f}s across {len(scenes)} scenes")

            voice = os.path.join(Config.OUTPUT_DIR, f"voice_{ts}.wav")
            temp_files.append(voice)
            build_voice_track(audio_files, durations, voice)

            final_audio = voice
            music = pick_music(Config.MUSIC_DIR)
            if music:
                Logger.info(f"Mixing background music: {os.path.basename(music)}")
                mixed = os.path.join(Config.OUTPUT_DIR, f"mix_{ts}.wav")
                temp_files.append(mixed)
                final_audio = mix_music(voice, music, mixed, total, Config.MUSIC_VOLUME)

            video_path = os.path.join(Config.OUTPUT_DIR, f"video_{ts}.mp4")
            Logger.info(f"Rendering stickman animation ({Config.STICKMAN_WIDTH}px wide)...")
            try:
                frames = stickman_engine.render(scenes, durations, video_path, final_audio,
                                                width=Config.STICKMAN_WIDTH,
                                                default_theme=script.get("theme", "light"))
            except Exception as e:
                Logger.error(f"Video rendering failed: {e}")
                return None
            Logger.info(f"Rendered {frames} frames")
        finally:
            for f in temp_files:
                try:
                    os.remove(f)
                except OSError:
                    pass

        if not os.path.exists(video_path):
            Logger.error("Final video file was not created")
            return None

        size_mb = os.path.getsize(video_path) / (1024 * 1024)
        Logger.success(f"Final video saved: {size_mb:.2f} MB")
        return {
            "video_path": video_path,
            "title": script.get("title", topic)[:100],
            "description": script.get("description", ""),
            "tags": script.get("tags", ["shorts"]),
        }

    # ------------------------------------------------------------ terminal (قديم)
    def _generate_terminal(self, topic: str, language: str = "en", format_type: str = "quiz"):
        from src.terminal_shorts_generator import build_terminal_short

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
