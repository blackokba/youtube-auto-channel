import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Central configuration, sourced from environment variables (.env)."""

    # Language and content - a video is generated in a randomly-chosen
    # language from this list on each run, so the channel publishes in
    # multiple languages instead of just one.
    LANGUAGES = [l.strip() for l in os.getenv("LANGUAGES", "ar,en,fr").split(",") if l.strip()]
    LANGUAGE = LANGUAGES[0] if LANGUAGES else "ar"  # default/back-compat

    # Video formats to rotate through - one is picked at random each run.
    # facts (default trivia style), quiz, would_you_rather, ranking,
    # text_message, news
    VIDEO_FORMATS = [f.strip() for f in os.getenv(
        "VIDEO_FORMATS", "facts,quiz,would_you_rather,ranking,text_message,news,epic_quiz"
    ).split(",") if f.strip()]

    # Video settings
    VIDEO_QUALITY = os.getenv("VIDEO_QUALITY", "high")  # low, medium, high
    VIDEO_DURATION = int(os.getenv("VIDEO_DURATION", "30"))

    # Scheduling
    SCHEDULE_INTERVAL = int(os.getenv("SCHEDULE_INTERVAL", "24"))  # hours, 0 = disabled
    AUTO_UPLOAD = os.getenv("AUTO_UPLOAD", "true").lower() == "true"

    # YouTube settings
    PRIVACY_STATUS = os.getenv("PRIVACY_STATUS", "public")  # public, unlisted, private
    MAKE_FOR_KIDS = os.getenv("MAKE_FOR_KIDS", "false").lower() == "true"

    # API keys / credentials
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    PEXELS_API_KEY = os.getenv("PEXELS_API_KEY")
    YOUTUBE_CLIENT_ID = os.getenv("YOUTUBE_CLIENT_ID")
    YOUTUBE_CLIENT_SECRET = os.getenv("YOUTUBE_CLIENT_SECRET")
    YOUTUBE_REFRESH_TOKEN = os.getenv("YOUTUBE_REFRESH_TOKEN")

    # Notifications
    DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")

    # Directories (always relative to the project root, regardless of cwd)
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    OUTPUT_DIR = os.path.join(BASE_DIR, "output")
    DATA_DIR = os.path.join(BASE_DIR, "data")
    LOGS_DIR = os.path.join(BASE_DIR, "logs")

    # Quality presets used by the video generator
    QUALITY_PRESETS = {
        "low": {"preset": "ultrafast", "bitrate": "1500k"},
        "medium": {"preset": "fast", "bitrate": "3000k"},
        "high": {"preset": "medium", "bitrate": "6000k"},
    }

    @classmethod
    def ensure_dirs(cls):
        for d in (cls.OUTPUT_DIR, cls.DATA_DIR, cls.LOGS_DIR):
            os.makedirs(d, exist_ok=True)

    @classmethod
    def quality_settings(cls):
        return cls.QUALITY_PRESETS.get(cls.VIDEO_QUALITY, cls.QUALITY_PRESETS["high"])

    @classmethod
    def display(cls):
        print("\n" + "=" * 60)
        print("⚙️  CURRENT CONFIGURATION")
        print("=" * 60)
        print(f"Languages:           {', '.join(cls.LANGUAGES)}")
        print(f"Video Formats:       {', '.join(cls.VIDEO_FORMATS)}")
        print(f"Video Quality:       {cls.VIDEO_QUALITY}")
        print(f"Video Duration:      {cls.VIDEO_DURATION}s")
        interval_desc = "disabled" if cls.SCHEDULE_INTERVAL <= 0 else f"every {cls.SCHEDULE_INTERVAL}h"
        print(f"Schedule Interval:   {interval_desc}")
        print(f"Auto Upload:         {cls.AUTO_UPLOAD}")
        print(f"Privacy Status:      {cls.PRIVACY_STATUS}")
        print(f"Made for Kids:       {cls.MAKE_FOR_KIDS}")
        print(f"Gemini API Key:      {'✅ set' if cls.GEMINI_API_KEY else '➖ not set (using built-in stories)'}")
        print(f"Pexels API Key:      {'✅ set' if cls.PEXELS_API_KEY else '➖ not set (using generated backgrounds)'}")
        yt_ok = all([cls.YOUTUBE_CLIENT_ID, cls.YOUTUBE_CLIENT_SECRET, cls.YOUTUBE_REFRESH_TOKEN])
        print(f"YouTube Credentials: {'✅ configured' if yt_ok else '❌ incomplete'}")
        print(f"Discord Webhook:     {'✅ set' if cls.DISCORD_WEBHOOK_URL else '➖ not configured'}")
        print("=" * 60 + "\n")
