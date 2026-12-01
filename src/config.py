"""
Config.py - الإعدادات المركزية لكل المشروع.
كل القيم كتجي من متغيرات البيئة (GitHub Secrets فـ Actions، أو ملف .env محليًا).
"""
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


class Config:
    # ==================== المسارات ====================
    BASE_DIR = Path(__file__).resolve().parent.parent
    DATA_DIR = os.path.join(BASE_DIR, "data")
    OUTPUT_DIR = os.path.join(BASE_DIR, "output")
    MODELS_DIR = os.path.join(BASE_DIR, "models", "piper")

    # ==================== المفاتيح / الأسرار ====================
    GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "") or os.environ.get("GIMINI_API", "")
    OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "") or os.environ.get("OPEN_IA_S", "")
    PEXELS_API_KEY = os.environ.get("PEXELS_API_KEY", "") or os.environ.get("PEXELS_API", "")
    YOUTUBE_CLIENT_ID = os.environ.get("YOUTUBE_CLIENT_ID", "")
    YOUTUBE_CLIENT_SECRET = os.environ.get("YOUTUBE_CLIENT_SECRET", "")
    YOUTUBE_REFRESH_TOKEN = os.environ.get("YOUTUBE_REFRESH_TOKEN", "")
    DISCORD_WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL", "")

    # ==================== إعدادات المحتوى ====================
    LANGUAGES = ["en"]   # إنجليزية فقط — احترافية وثابتة

    # الأسلوب البصري: "stickman" (الافتراضي) أو "terminal" (الأسلوب القديم)
    VIDEO_STYLE = os.environ.get("VIDEO_STYLE", "stickman").strip().lower()

    # صيغ أسلوب Terminal القديم
    VIDEO_FORMATS = ["quiz", "facts", "news"]

    # صيغ أسلوب Stickman: explainer (سؤال فضول)، myth (خرافة مقابل حقيقة)، story (حوار بشخصيتين)
    STICKMAN_FORMATS = ["explainer", "myth", "story"]

    # ==================== إعدادات Stickman ====================
    STICKMAN_WIDTH = int(os.environ.get("STICKMAN_WIDTH", "720"))   # 720 (سريع) أو 1080 (أبطأ)
    SCENE_PAD_SECONDS = 0.45         # صمت قصير بعد نهاية كلام كل مشهد
    MIN_SCENE_SECONDS = 2.5
    MUSIC_DIR = os.path.join(BASE_DIR, "assets", "music")   # ضع هنا ملفات mp3 (اختياري)
    MUSIC_VOLUME = float(os.environ.get("MUSIC_VOLUME", "0.07"))
    # للاختبار فقط: لو فشل كل محركات الصوت، يولّد صمتًا بمدة تقريبية بدل إيقاف الفيديو
    ALLOW_SILENT_TTS = os.environ.get("ALLOW_SILENT_TTS", "0") == "1"

    # ==================== إعدادات الفيديو (Terminal Shorts) ====================
    VIDEO_WIDTH = 1080
    VIDEO_HEIGHT = 1920
    VIDEO_FPS = 30

    NUM_QUESTIONS = 3               # عدد الأسئلة بكل فيديو
    SECONDS_PER_QUESTION = 20.0     # كل سؤال = 20 ثانية بالضبط
    OUTRO_SECONDS = 5.0             # بطاقة Subscribe فالآخر
    VIDEO_DURATION_SECONDS = NUM_QUESTIONS * SECONDS_PER_QUESTION + OUTRO_SECONDS  # 65.0

    # ==================== إعدادات الرفع ====================
    AUTO_UPLOAD = os.environ.get("AUTO_UPLOAD", "true").lower() == "true"
    UPLOAD_PRIVACY = os.environ.get("UPLOAD_PRIVACY", "public")

    # ==================== الجدولة (وضع --schedule المحلي) ====================
    SCHEDULE_INTERVAL_HOURS = int(os.environ.get("SCHEDULE_INTERVAL_HOURS", "6"))

    @classmethod
    def formats(cls):
        return cls.STICKMAN_FORMATS if cls.VIDEO_STYLE == "stickman" else cls.VIDEO_FORMATS

    @classmethod
    def ensure_dirs(cls):
        for d in (cls.DATA_DIR, cls.OUTPUT_DIR, cls.MODELS_DIR):
            os.makedirs(d, exist_ok=True)

    @classmethod
    def display(cls):
        print("\n" + "=" * 60)
        print("⚙️  CONFIGURATION")
        print("=" * 60)
        print(f"GROQ_API_KEY:          {'✅ set' if cls.GROQ_API_KEY else '❌ missing'}")
        print(f"GEMINI_API_KEY:        {'✅ set' if cls.GEMINI_API_KEY else '➖ not set (optional fallback)'}")
        print(f"OPENAI_API_KEY:        {'✅ set' if cls.OPENAI_API_KEY else '➖ not set (optional fallback)'}")
        print(f"PEXELS_API_KEY:        {'✅ set' if cls.PEXELS_API_KEY else '➖ not set (optional backgrounds)'}")
        print(f"YOUTUBE_CLIENT_ID:     {'✅ set' if cls.YOUTUBE_CLIENT_ID else '❌ missing'}")
        print(f"YOUTUBE_CLIENT_SECRET: {'✅ set' if cls.YOUTUBE_CLIENT_SECRET else '❌ missing'}")
        print(f"YOUTUBE_REFRESH_TOKEN: {'✅ set' if cls.YOUTUBE_REFRESH_TOKEN else '❌ missing'}")
        print(f"DISCORD_WEBHOOK_URL:   {'✅ set' if cls.DISCORD_WEBHOOK_URL else '➖ not set'}")
        print(f"LANGUAGES:             {cls.LANGUAGES}")
        print(f"VIDEO_STYLE:           {cls.VIDEO_STYLE}")
        print(f"VIDEO_FORMATS:         {cls.formats()}")
        print(f"AUTO_UPLOAD:           {cls.AUTO_UPLOAD}")
        if cls.VIDEO_STYLE == "stickman":
            print(f"STICKMAN_WIDTH:        {cls.STICKMAN_WIDTH}px")
        else:
            print(f"VIDEO_DURATION:        {cls.VIDEO_DURATION_SECONDS}s")
        print("=" * 60 + "\n")
