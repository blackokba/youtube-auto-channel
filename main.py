import os
import json
import random
from src.generator import VideoGenerator
from src.uploader import YouTubeUploader

OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)
USED_TOPICS_FILE = "used_topics.json"


def load_topics():
    try:
        with open("topics.txt", "r", encoding="utf-8") as f:
            topics = [line.strip() for line in f if line.strip()]
        return topics
    except:
        return ["حقيقة غريبة عن جسم الإنسان", "حادثة غامضة", "حيوان نادر"]


def get_next_topic():
    all_topics = load_topics()
    used_topics = []
    if os.path.exists(USED_TOPICS_FILE):
        try:
            with open(USED_TOPICS_FILE, "r", encoding="utf-8") as f:
                used_topics = json.load(f)
        except:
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


def main():
    try:
        print("="*60)
        print("🎬 بدء تشغيل مولد الفيديو")
        print("="*60)
        
        topic = get_next_topic()
        print(f"📌 الموضوع: {topic}")
        
        generator = VideoGenerator()
        video_data = generator.generate_video(topic)
        
        if not video_data:
            print("❌ فشل توليد الفيديو")
            return
        
        uploader = YouTubeUploader()
        video_id = uploader.upload_video(
            video_path=video_data["video_path"],
            title=video_data.get("title", topic),
            description=video_data.get("description", "")
        )
        
        if video_id:
            print(f"✅ تم رفع الفيديو بنجاح! 🎉")
            print(f"🔗 https://youtube.com/shorts/{video_id}")
        else:
            print("❌ فشل رفع الفيديو")
            
    except Exception as e:
        print(f"❌ خطأ: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
