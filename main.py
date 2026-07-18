import os
import json
import random
import time
from datetime import datetime
from src.generator import VideoGenerator
from src.uploader import YouTubeUploader

OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

USED_TOPICS_FILE = "used_topics.json"


def load_topics():
    """قراءة المواضيع من topics.txt"""
    try:
        with open("topics.txt", "r", encoding="utf-8") as f:
            topics = [line.strip() for line in f if line.strip()]
        return topics
    except FileNotFoundError:
        print("⚠️ topics.txt غير موجود")
        return [
            "حقيقة غريبة عن جسم الإنسان",
            "حادثة غامضة لم تُحل حتى الآن",
            "حيوان نادر له قدرات خارقة",
            "اختراع غريب غيّر التاريخ"
        ]


def get_used_topics():
    """قراءة المواضيع المستخدمة"""
    if os.path.exists(USED_TOPICS_FILE):
        try:
            with open(USED_TOPICS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return []
    return []


def save_used_topics(used_topics):
    """حفظ المواضيع المستخدمة"""
    with open(USED_TOPICS_FILE, "w", encoding="utf-8") as f:
        json.dump(used_topics, f, ensure_ascii=False, indent=2)


def get_next_topic():
    """اختيار موضوع جديد غير مستخدم"""
    all_topics = load_topics()
    used_topics = get_used_topics()
    
    available = [t for t in all_topics if t not in used_topics]
    
    if not available:
        used_topics = []
        available = all_topics
    
    chosen = random.choice(available)
    used_topics.append(chosen)
    save_used_topics(used_topics)
    
    return chosen


def main():
    try:
        print("="*60)
        print("🚀 بدء تشغيل نظام إنتاج الفيديوهات التلقائي")
        print("="*60)

        topic_title = get_next_topic()
        print(f"📌 الموضوع المختار: {topic_title}")

        generator = VideoGenerator()
        video_data = generator.generate_video(topic_title)
        
        if not video_data or not video_data.get("video_path"):
            print("❌ فشل توليد الفيديو")
            return

        print(f"✅ تم توليد الفيديو: {video_data['video_path']}")

        uploader = YouTubeUploader()
        video_id = uploader.upload_video(
            video_path=video_data["video_path"],
            title=video_data.get("title", topic_title),
            description=video_data.get("description", "")
        )

        if video_id:
            print(f"✅ تم رفع الفيديو بنجاح! Video ID: {video_id}")
            print(f"🔗 https://youtube.com/shorts/{video_id}")
        else:
            print("❌ فشل رفع الفيديو")

    except Exception as e:
        print(f"❌ خطأ: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
