import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Configuration centralisée, 100% open source."""

    # Langues
    LANGUAGES = [l.strip() for l in os.getenv("LANGUAGES", "ar,en,fr,es,de,pt,it,ja,zh").split(",") if l.strip()]
    LANGUAGE = LANGUAGES[0] if LANGUAGES else "en"

    # Formats vidéo
    VIDEO_FORMATS = [f.strip() for f in os.getenv(
        "VIDEO_FORMATS", "facts,quiz,would_you_rather,ranking,text_message,news,epic_quiz"
    ).split(",") if f.strip()]

    # Paramètres vidéo
    VIDEO_QUALITY = os.getenv("VIDEO_QUALITY", "high")
    VIDEO_DURATION = int(os.getenv("VIDEO_DURATION", "30"))

    # Planification
    SCHEDULE_INTERVAL = int(os.getenv("SCHEDULE_INTERVAL", "24"))
    AUTO_UPLOAD = os.getenv("AUTO_UPLOAD", "true").lower() == "true"

    # YouTube
    PRIVACY_STATUS = os.getenv("PRIVACY_STATUS", "public")
    MAKE_FOR_KIDS = os.getenv("MAKE_FOR_KIDS", "false").lower() == "true"

    # API Keys
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    YOUTUBE_CLIENT_ID = os.getenv("YOUTUBE_CLIENT_ID")
    YOUTUBE_CLIENT_SECRET = os.getenv("YOUTUBE_CLIENT_SECRET")
    YOUTUBE_REFRESH_TOKEN = os.getenv("YOUTUBE_REFRESH_TOKEN")
    DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")

    # Animation
    ANIMATION_STYLE = os.getenv("ANIMATION_STYLE", "manim")  # manim, blender
    ENABLE_3D = os.getenv("ENABLE_3D", "false").lower() == "true"

    # Directories
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    OUTPUT_DIR = os.path.join(BASE_DIR, "output")
    DATA_DIR = os.path.join(BASE_DIR, "data")
    LOGS_DIR = os.path.join(BASE_DIR, "logs")
    MODELS_DIR = os.path.join(BASE_DIR, "models")

    # Quality presets
    QUALITY_PRESETS = {
        "low": {"preset": "ultrafast", "bitrate": "1500k"},
        "medium": {"preset": "fast", "bitrate": "3000k"},
        "high": {"preset": "medium", "bitrate": "6000k"},
    }

    @classmethod
    def ensure_dirs(cls):
        for d in (cls.OUTPUT_DIR, cls.DATA_DIR, cls.LOGS_DIR, cls.MODELS_DIR):
            os.makedirs(d, exist_ok=True)

    @classmethod
    def quality_settings(cls):
        return cls.QUALITY_PRESETS.get(cls.VIDEO_QUALITY, cls.QUALITY_PRESETS["high"])

    @classmethod
    def display(cls):
        print("\n" + "=" * 60)
        print("⚙️  CONFIGURATION OPEN SOURCE")
        print("=" * 60)
        print(f"Languages:           {', '.join(cls.LANGUAGES)}")
        print(f"Video Formats:       {', '.join(cls.VIDEO_FORMATS)}")
        print(f"Animation Style:     {cls.ANIMATION_STYLE}")
        print(f"3D Enabled:          {cls.ENABLE_3D}")
        print(f"Video Quality:       {cls.VIDEO_QUALITY}")
        print(f"Video Duration:      {cls.VIDEO_DURATION}s")
        interval_desc = "disabled" if cls.SCHEDULE_INTERVAL <= 0 else f"every {cls.SCHEDULE_INTERVAL}h"
        print(f"Schedule Interval:   {interval_desc}")
        print(f"Auto Upload:         {cls.AUTO_UPLOAD}")
        print(f"Privacy Status:      {cls.PRIVACY_STATUS}")
        print(f"Made for Kids:       {cls.MAKE_FOR_KIDS}")
        print(f"Groq API Key:        {'✅ set' if cls.GROQ_API_KEY else '❌ not set'}")
        yt_ok = all([cls.YOUTUBE_CLIENT_ID, cls.YOUTUBE_CLIENT_SECRET, cls.YOUTUBE_REFRESH_TOKEN])
        print(f"YouTube Credentials: {'✅ configured' if yt_ok else '❌ incomplete'}")
        print(f"Discord Webhook:     {'✅ set' if cls.DISCORD_WEBHOOK_URL else '➖ not configured'}")
        print("=" * 60 + "\n")
