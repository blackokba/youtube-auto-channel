#!/usr/bin/env python3
import os
import json
import random
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from src.generator import VideoGenerator
from src.uploader import YouTubeUploader

OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)
DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)

USED_TOPICS_FILE = os.path.join(DATA_DIR, "used_topics.json")

def load_topics():
    """Load topics from file"""
    try:
        with open("topics.txt", "r", encoding="utf-8") as f:
            topics = [line.strip() for line in f if line.strip()]
        print(f"✅ Loaded {len(topics)} topics")
        return topics
    except Exception as e:
        print(f"❌ Error loading topics: {e}")
        return ["حقيقة غريبة عن جسم الإنسان"]

def get_next_topic():
    """Get next topic, avoiding duplicates"""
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

def generate_and_upload_video(topic=None):
    """Generate and upload a video"""
    try:
        print("\n" + "="*60)
        print("🎬 Starting Video Generation")
        print("="*60 + "\n")
        
        if not topic:
            topic = get_next_topic()
        
        print(f"📌 Topic: {topic}\n")
        
        # Generate video
        print("🎨 Generating video...")
        generator = VideoGenerator()
        video_data = generator.generate_video(topic)
        
        if not video_data:
            print("❌ Video generation failed")
            return False
        
        print("✅ Video generated successfully\n")
        
        # Upload video
        auto_upload = os.getenv("AUTO_UPLOAD", "true").lower() == "true"
        
        if auto_upload:
            print("📤 Uploading to YouTube...")
            uploader = YouTubeUploader()
            video_id = uploader.upload_video(
                video_path=video_data["video_path"],
                title=video_data.get("title", topic),
                description=video_data.get("description", "")
            )
            
            if video_id:
                print(f"\n✅ Video uploaded successfully!")
                print(f"🔗 https://youtube.com/shorts/{video_id}\n")
                return True
            else:
                print("❌ Video upload failed")
                return False
        else:
            print("⏭️ Auto-upload disabled - video ready in output/\n")
            return True
    
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    if len(sys.argv) > 1:
        if sys.argv[1] == "--once":
            print("\n🎬 Generating one video...")
            success = generate_and_upload_video()
            sys.exit(0 if success else 1)
        elif sys.argv[1] == "--topic" and len(sys.argv) > 2:
            topic = " ".join(sys.argv[2:])
            print(f"\n🎬 Generating video for: {topic}")
            success = generate_and_upload_video(topic)
            sys.exit(0 if success else 1)
        else:
            print("Usage: python main.py [--once] [--topic 'topic name']")
            sys.exit(0)
    else:
        # Default: generate one video
        success = generate_and_upload_video()
        sys.exit(0 if success else 1)
