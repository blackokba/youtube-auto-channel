import os
import random
import requests
import time
import json
from datetime import datetime

OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# مفتاح Agnes AI (سجل مجاناً على Agnes AI)
AGNES_API_KEY = os.environ.get("AGNES_API_KEY", "your_free_key_here")
AGNES_API_URL = "https://api.agnes-ai.com/v1/videos"

def pick_topic():
    try:
        with open("topics.txt", "r", encoding="utf-8") as f:
            topics = [line.strip() for line in f if line.strip()]
        return random.choice(topics)
    except:
        return "حقائق مذهلة"

def generate_video_with_agnes(prompt, output_path):
    """توليد فيديو كرتوني متحرك باستخدام Agnes AI"""
    try:
        print("🎬 توليد فيديو كرتوني متحرك...")
        
        response = requests.post(
            AGNES_API_URL,
            headers={"Authorization": f"Bearer {AGNES_API_KEY}"},
            json={
                "prompt": f"أسلوب كرتوني متحرك، {prompt}، جودة عالية",
                "model": "agnes-video-2.0",
                "duration": 15,
                "aspect_ratio": "9:16",
                "style": "cartoon"
            },
            timeout=120
        )
        
        if response.status_code == 200:
            data = response.json()
            video_url = data.get("video_url")
            
            if video_url:
                # تحميل الفيديو
                video_response = requests.get(video_url, stream=True)
                with open(output_path, 'wb') as f:
                    for chunk in video_response.iter_content(chunk_size=8192):
                        f.write(chunk)
                
                print(f"✅ تم توليد الفيديو: {output_path}")
                return True
                
    except Exception as e:
        print(f"❌ فشل توليد الفيديو: {e}")
    
    return False

def main():
    try:
        print("="*60)
        print("🚀 بدء توليد الفيديو الكرتوني المتحرك")
        print("="*60)
        
        # اختيار موضوع
        topic = pick_topic()
        print(f"📌 الموضوع: {topic}")
        
        # توليد نص
        script = f"قصة كرتونية قصيرة عن {topic}، بأسلوب مشوق وجذاب"
        
        # توليد فيديو كرتوني متحرك
        video_path = f"{OUTPUT_DIR}/final_video.mp4"
        success = generate_video_with_agnes(script, video_path)
        
        if success:
            # حفظ البيانات للرفع
            with open(f"{OUTPUT_DIR}/title.txt", "w", encoding="utf-8") as f:
                f.write(f"#shorts {topic}")
            with open(f"{OUTPUT_DIR}/description.txt", "w", encoding="utf-8") as f:
                f.write(script + "\n\n#shorts #كرتون #رسوم_متحركة #حقائق")
            
            print("="*60)
            print("✅ تم إنشاء الفيديو الكرتوني المتحرك بنجاح!")
            print("="*60)
        else:
            print("❌ فشل إنشاء الفيديو")
            
    except Exception as e:
        print(f"❌ خطأ: {e}")

if __name__ == "__main__":
    main()
