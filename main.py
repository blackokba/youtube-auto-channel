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
    """Load topics from file"""
    try:
        with open(TOPICS_FILE, "r", encoding="utf-8") as f:
            topics = [line.strip() for line in f if line.strip()]
        Logger.info(f"Loaded {len(topics)} topics")
        return topics
    except Exception as e:
        Logger.error(f"Error loading topics: {e}")
        return ["حقيقة غريبة عن جسم الإنسان"]


def get_next_topic():
    """Get next topic, avoiding duplicates"""
    all_topics = load_topics()
    used_topics = []

    if os.path.exists(USED_TOPICS_FILE):
        try:
            with open(USED_TOPICS_FILE, "r", encoding="utf-8") as f:
                used_topics = json.load(f)
        except Exception:
            pass

    available = [t for t in all_topics if t not in used_topics]
    if not available:
        used_topics = []
        available = all_topics

    chosen = random.choice(available)
    used_topics.append(chosen)

    with open(USED_TOPICS_FILE, "w", encoding="utf-8") as f:
        json.dump(used_topics, f, ensure_ascii=False, indent=2)

    return chosen


def record_upload(video_id, title, topic):
    """Append a successful upload to the history file used by --stats"""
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
        "url": f"https://youtube.com/shorts/{video_id}",
        "uploaded_at": datetime.now().isoformat(),
    })

    with open(UPLOADED_VIDEOS_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)


def generate_and_upload_video(topic=None):
    """Generate and upload a video"""
    try:
        Logger.info("=" * 60)
        Logger.info("🎬 Starting Video Generation")
        Logger.info("=" * 60)

        if not topic:
            topic = get_next_topic()

        Logger.info(f"Topic: {topic}")

        generator = VideoGenerator()
        video_data = generator.generate_video(topic)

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
                description=video_data.get("description", "")
            )

            if video_id:
                url = f"https://youtube.com/shorts/{video_id}"
                Logger.success(f"Video uploaded successfully! {url}")
                record_upload(video_id, video_data.get("title", topic), topic)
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
    """Test API connections (--test)"""
    print("\n" + "=" * 60)
    print("🧪 TESTING API CONNECTIONS")
    print("=" * 60)

    # Pexels
    if Config.PEXELS_API_KEY:
        try:
            import requests
            r = requests.get(
                "https://api.pexels.com/v1/search",
                headers={"Authorization": Config.PEXELS_API_KEY},
                params={"query": "nature", "per_page": 1},
                timeout=15,
            )
            print(f"Pexels API:   {'✅ OK' if r.status_code == 200 else f'❌ HTTP {r.status_code}'}")
        except Exception as e:
            print(f"Pexels API:   ❌ {e}")
    else:
        print("Pexels API:   ➖ not configured (will use generated backgrounds)")

    # Gemini
    if Config.GEMINI_API_KEY:
        from src.gemini_integration import generate_story_with_gemini
        result = generate_story_with_gemini("اختبار")
        print(f"Gemini API:   {'✅ OK' if result else '❌ failed - check key/quota'}")
    else:
        print("Gemini API:   ➖ not configured (will use built-in stories)")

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
        print("Discord:      ✅ configured (not test-pinged to avoid spamming your channel)")
    else:
        print("Discord:      ➖ not configured")

    print("=" * 60 + "\n")


def show_stats():
    """Show channel/upload statistics (--stats)"""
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
    print("Usage: python main.py [--once] [--topic 'topic name'] [--schedule] "
          "[--config] [--test] [--stats] [--list-topics]")


if __name__ == "__main__":
    args = sys.argv[1:]

    if not args or args[0] == "--once":
        Logger.info("Generating one video...")
        success = generate_and_upload_video()
        sys.exit(0 if success else 1)

    elif args[0] == "--topic" and len(args) > 1:
        topic = " ".join(args[1:])
        Logger.info(f"Generating video for: {topic}")
        success = generate_and_upload_video(topic)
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
