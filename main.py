#!/usr/bin/env python3
import os
import json
import random
import sys
from datetime import datetime

from src.config import Config
from src.logger import Logger
from src.generator import VideoGenerator
from src.uploader import YouTubeUploader
from src.scheduler import VideoScheduler
from src.notifications import send_discord_notification

Config.ensure_dirs()

USED_TOPICS_FILE = os.path.join(Config.DATA_DIR, "used_topics.json")
UPLOADED_VIDEOS_FILE = os.path.join(Config.DATA_DIR, "uploaded_videos.json")
TOPICS_FILE = os.path.join(Config.BASE_DIR, "topics.txt")


def load_topics():
    """Load fallback topics from file."""
    try:
        with open(TOPICS_FILE, "r", encoding="utf-8") as f:
            topics = [line.strip() for line in f if line.strip()]
        Logger.info(f"Loaded {len(topics)} fallback topics")
        return topics
    except Exception as e:
        Logger.error(f"Error loading topics: {e}")
        return ["Amazing facts about space"]


def pick_language():
    return random.choice(Config.LANGUAGES)


def pick_format():
    return random.choice(Config.VIDEO_FORMATS)


def get_next_topic(language):
    """Find a topic via AI or static list, avoiding repeats."""
    from src.topic_finder import find_topic

    all_used = []
    if os.path.exists(USED_TOPICS_FILE):
        try:
            with open(USED_TOPICS_FILE, "r", encoding="utf-8") as f:
                all_used = json.load(f)
        except Exception:
            pass

    prefix = f"{language}:"
    used_for_lang = [t[len(prefix):] for t in all_used if t.startswith(prefix)]

    static_topics = load_topics()
    topic = find_topic(language, static_topics, used_for_lang)

    all_used.append(f"{prefix}{topic}")
    with open(USED_TOPICS_FILE, "w", encoding="utf-8") as f:
        json.dump(all_used, f, ensure_ascii=False, indent=2)

    return topic


def record_upload(video_id, title, topic, language, format_type):
    """Append a successful upload to history."""
    history = []
    if os.path.exists(UPLOADED_VIDEOS_FILE):
        try:
            with open(UPLOADED_VIDEOS_FILE, "r", encoding="utf-8") as f:
                history = json.load(f)
        except Exception:
            pass

    history.append({
        "video_id": video_id,
        "title": title,
        "topic": topic,
        "language": language,
        "format": format_type,
        "url": f"https://youtube.com/shorts/{video_id}",
        "uploaded_at": datetime.now().isoformat(),
    })

    with open(UPLOADED_VIDEOS_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)


def generate_and_upload_video(topic=None, language=None, format_type=None):
    """Generate and upload an animated video."""
    try:
        Logger.info("=" * 60)
        Logger.info("🎬 Starting Animated Video Generation")
        Logger.info("=" * 60)

        if not language:
            language = pick_language()

        if not format_type:
            format_type = pick_format()

        if not topic:
            topic = get_next_topic(language)

        Logger.info(f"Topic: {topic} [{language}/{format_type}]")

        generator = VideoGenerator()
        video_data = generator.generate_video(topic, language, format_type)

        if not video_data:
            Logger.error("Video generation failed")
            send_discord_notification(f"Video generation failed for topic: {topic}", is_error=True)
            return False

        Logger.success("Video generated successfully")

        if Config.AUTO_UPLOAD:
            Logger.info("Uploading to YouTube...")
            uploader = YouTubeUploader()
            video_id = uploader.upload_video(
                video_path=video_data["video_path"],
                title=video_data.get("title", topic),
                description=video_data.get("description", ""),
                tags=video_data.get("tags"),
            )

            if video_id:
                url = f"https://youtube.com/shorts/{video_id}"
                Logger.success(f"Video uploaded successfully! {url}")
                record_upload(video_id, video_data.get("title", topic), topic, language, format_type)
                send_discord_notification(f"New video uploaded: {url}")
                return True
            else:
                Logger.error("Video upload failed")
                send_discord_notification(f"Upload failed for topic: {topic}", is_error=True)
                return False
        else:
            Logger.info("Auto-upload disabled - video ready in output/")
            return True

    except Exception as e:
        Logger.error(f"Error: {e}")
        import traceback
        traceback.print_exc()
        send_discord_notification(f"Unexpected error: {e}", is_error=True)
        return False


def test_connections():
    """Test API connections."""
    print("\n" + "=" * 60)
    print("🧪 TESTING CONNECTIONS")
    print("=" * 60)

    # Groq
    if Config.GROQ_API_KEY:
        try:
            from src.groq_integration import generate_story_with_groq
            result = generate_story_with_groq("test")
            print(f"Groq API:     {'✅ OK' if result else '❌ failed - check key/quota'}")
        except Exception as e:
            print(f"Groq API:     ❌ {e}")
    else:
        print("Groq API:     ❌ not configured (will use fallback templates)")

    # Piper TTS
    try:
        from src.tts_engine import generate_audio
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            test_path = f.name
        result = generate_audio("Hello world", test_path, "en")
        if result and os.path.exists(result):
            print(f"Piper TTS:    ✅ OK")
            os.unlink(result)
        else:
            print(f"Piper TTS:    ❌ failed - check models installed")
    except Exception as e:
        print(f"Piper TTS:    ❌ {e}")

    # Manim
    try:
        import manim
        print(f"Manim:        ✅ OK (v{manim.__version__})")
    except ImportError:
        print(f"Manim:        ❌ not installed")

    # YouTube
    if all([Config.YOUTUBE_CLIENT_ID, Config.YOUTUBE_CLIENT_SECRET, Config.YOUTUBE_REFRESH_TOKEN]):
        try:
            uploader = YouTubeUploader()
            uploader.get_authenticated_service()
            print("YouTube API:  ✅ OK")
        except Exception as e:
            print(f"YouTube API:  ❌ {e}")
    else:
        print("YouTube API:  ❌ credentials incomplete")

    # Discord
    if Config.DISCORD_WEBHOOK_URL:
        print("Discord:      ✅ configured")
    else:
        print("Discord:      ➖ not configured")

    print("=" * 60 + "\n")


def show_stats():
    """Show channel/upload statistics."""
    history = []
    if os.path.exists(UPLOADED_VIDEOS_FILE):
        try:
            with open(UPLOADED_VIDEOS_FILE, "r", encoding="utf-8") as f:
                history = json.load(f)
        except Exception:
            pass

    print("\n" + "=" * 60)
    print("📈 CHANNEL STATISTICS")
    print("=" * 60)
    print(f"Total videos uploaded: {len(history)}")
    if history:
        print(f"Most recent: {history[-1]['title']} ({history[-1]['uploaded_at']})")
        print(f"  {history[-1]['url']}")
        from collections import Counter
        format_counts = Counter(h.get("format", "facts") for h in history)
        lang_counts = Counter(h.get("language", "?") for h in history)
        print(f"By format: {dict(format_counts)}")
        print(f"By language: {dict(lang_counts)}")
    print("=" * 60 + "\n")

    scheduler_stats_file = os.path.join(Config.DATA_DIR, "scheduler_stats.json")
    if os.path.exists(scheduler_stats_file):
        try:
            with open(scheduler_stats_file, "r") as f:
                stats = json.load(f)
            print("📊 SCHEDULER STATS")
            print("=" * 60)
            for k, v in stats.items():
                print(f"{k}: {v}")
            print("=" * 60 + "\n")
        except Exception:
            pass


def print_usage():
    print("Usage: python main.py [--once] [--topic 'topic name' [--lang en] [--format quiz]] "
          "[--schedule] [--config] [--test] [--stats] [--list-topics]")


if __name__ == "__main__":
    args = sys.argv[1:]

    if not args or args[0] == "--once":
        Logger.info("Generating one animated video...")
        success = generate_and_upload_video()
        sys.exit(0 if success else 1)

    elif args[0] == "--topic" and len(args) > 1:
        rest = args[1:]
        language = None
        format_type = None
        if "--lang" in rest:
            idx = rest.index("--lang")
            if idx + 1 < len(rest):
                language = rest[idx + 1]
            rest = rest[:idx] + rest[idx + 2:]
        if "--format" in rest:
            idx = rest.index("--format")
            if idx + 1 < len(rest):
                format_type = rest[idx + 1]
            rest = rest[:idx] + rest[idx + 2:]
        topic = " ".join(rest)
        suffix = " ".join(f"[{v}]" for v in (language, format_type) if v)
        Logger.info(f"Generating video for: {topic} {suffix}".strip())
        success = generate_and_upload_video(topic, language, format_type)
        sys.exit(0 if success else 1)

    elif args[0] == "--schedule":
        scheduler = VideoScheduler(generate_and_upload_video)
        scheduler.start()

    elif args[0] == "--config":
        Config.display()

    elif args[0] == "--test":
        test_connections()

    elif args[0] == "--stats":
        show_stats()

    elif args[0] == "--list-topics":
        topics = load_topics()
        print(f"\n📋 {len(topics)} topics available:\n")
        for i, t in enumerate(topics, 1):
            print(f"  {i}. {t}")
        print()

    else:
        print_usage()
        sys.exit(0)
