import random
import re
import requests
import os
import time
from moviepy.editor import (
    VideoFileClip, ImageClip, concatenate_videoclips, 
    ColorClip, AudioFileClip, CompositeVideoClip
)
from moviepy.audio.AudioClip import AudioClip
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import json
from datetime import datetime

OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
FPS = 24
MIN_DURATION = 20

# مفتاح Pixabay API
PIXABAY_API_KEY = "56737680-910ae18f96341e420dd4faaec"


def pick_topic():
    """اختيار موضوع عشوائي"""
    try:
        with open("topics.txt", "r", encoding="utf-8") as f:
            topics = [line.strip() for line in f if line.strip()]
        return random.choice(topics) if topics else "حقائق مذهلة"
    except:
        return "حقائق مذهلة عن العالم"


def generate_script(topic):
    """توليد نص"""
    try:
        prompt = f"اكتب 6 جمل مفيدة بالعربية عن: {topic}"
        url = "https://text.pollinations.ai/" + requests.utils.quote(prompt)
        r = requests.get(url, timeout=30)
        script = r.text.strip()
        if len(script) > 100:
            return script
    except:
        pass
    
    return f"""هل تعلم أن {topic}؟ 
    هذه حقيقة مذهلة ستغير نظرتك للعالم. 
    هناك العديد من الأسرار المخفية حول هذا الموضوع. 
    اكتشف معنا المزيد من المعلومات المثيرة. 
    اشترك في القناة للمزيد من الحقائق المدهشة. 
    شارك هذا الفيديو مع أصدقائك لتعم الفائدة."""


def search_pixabay_videos(query, per_page=5):
    """البحث عن فيديوهات في Pixabay"""
    try:
        url = "https://pixabay.com/api/videos/"
        params = {
            "key": PIXABAY_API_KEY,
            "q": query,
            "per_page": per_page,
            "video_type": "all",  # all, film, animation
            "orientation": "vertical"  # للحصول على فيديوهات عمودية
        }
        
        print(f"🔍 البحث عن فيديوهات: {query}")
        response = requests.get(url, params=params, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            videos = data.get("hits", [])
            print(f"✅ تم العثور على {len(videos)} فيديو")
            return videos
        else:
            print(f"⚠️ خطأ في البحث: {response.status_code}")
            return []
            
    except Exception as e:
        print(f"❌ فشل البحث: {e}")
        return []


def download_video_from_pixabay(video_data, output_path):
    """تحميل فيديو من Pixabay"""
    try:
        # الحصول على رابط الفيديو
        video_files = video_data.get("videos", {})
        
        # اختيار أفضل جودة متاحة
        video_url = None
        for quality in ["large", "medium", "small"]:
            if quality in video_files:
                video_url = video_files[quality].get("url")
                if video_url:
                    break
        
        if not video_url:
            print("⚠️ لا يوجد رابط فيديو متاح")
            return False
        
        print(f"📥 تحميل فيديو...")
        response = requests.get(video_url, stream=True, timeout=60)
        
        if response.status_code == 200:
            with open(output_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
            
            if os.path.exists(output_path) and os.path.getsize(output_path) > 1024:
                size = os.path.getsize(output_path) / (1024 * 1024)
                print(f"✅ تم تحميل الفيديو: {size:.2f} MB")
                return True
        
        return False
        
    except Exception as e:
        print(f"❌ فشل التحميل: {e}")
        return False


def create_image_with_text(text, color, output_path):
    """إنشاء صورة مع نص (للحالات البديلة)"""
    img = Image.new('RGB', (VIDEO_WIDTH, VIDEO_HEIGHT), color=color)
    draw = ImageDraw.Draw(img)
    
    # إضافة أشكال عشوائية
    for _ in range(5):
        x = random.randint(50, VIDEO_WIDTH-50)
        y = random.randint(50, VIDEO_HEIGHT-50)
        r = random.randint(50, 300)
        colors_light = [
            (255, 255, 255, 50),
            (255, 255, 200, 40),
            (200, 255, 255, 40)
        ]
        draw.ellipse([x-r, y-r, x+r, y+r], fill=random.choice(colors_light))
    
    # إضافة نص
    try:
        font = ImageFont.load_default()
        
        # تقسيم النص إلى سطور
        words = text.split()
        lines = []
        current_line = []
        for word in words:
            current_line.append(word)
            if len(' '.join(current_line)) > 20:
                lines.append(' '.join(current_line))
                current_line = []
        if current_line:
            lines.append(' '.join(current_line))
        
        # رسم النص
        y_position = VIDEO_HEIGHT // 2 - (len(lines) * 30)
        for line in lines:
            bbox = draw.textbbox((0, 0), line, font=font)
            text_width = bbox[2] - bbox[0]
            x_position = (VIDEO_WIDTH - text_width) // 2
            draw.text((x_position+2, y_position+2), line, fill=(0, 0, 0), font=font)
            draw.text((x_position, y_position), line, fill=(255, 255, 255), font=font)
            y_position += 40
    except:
        pass
    
    img.save(output_path, 'JPEG', quality=85)
    return output_path


def get_clip_from_video(video_path, duration):
    """استخراج مقطع من الفيديو"""
    try:
        if not os.path.exists(video_path):
            return None
            
        clip = VideoFileClip(video_path)
        
        # تقليل المدة
        if clip.duration > duration:
            # اختيار مقطع عشوائي
            start = random.uniform(0, clip.duration - duration)
            clip = clip.subclip(start, start + duration)
        elif clip.duration < duration:
            # تكرار الفيديو
            from moviepy.video.VideoClip import concatenate_videoclips
            repeats = int(duration / clip.duration) + 1
            clip = concatenate_videoclips([clip] * repeats)
            clip = clip.subclip(0, duration)
        
        # تغيير الحجم ليتناسب مع شاشة الهاتف
        clip = clip.resize((VIDEO_WIDTH, VIDEO_HEIGHT))
        
        return clip
    except Exception as e:
        print(f"⚠️ خطأ في معالجة الفيديو: {e}")
        return None


def create_fallback_clip(script_part, duration):
    """إنشاء مقطع بديل (خلفية ملونة مع نص)"""
    colors = [
        (41, 128, 185), (231, 76, 60), (46, 204, 113),
        (155, 89, 182), (241, 196, 15), (230, 126, 34),
        (52, 152, 219), (26, 188, 156), (142, 68, 173)
    ]
    color = random.choice(colors)
    img_path = f"{OUTPUT_DIR}/fallback_{int(time.time())}.jpg"
    create_image_with_text(script_part[:100], color, img_path)
    
    clip = ImageClip(img_path).set_duration(duration)
    return clip


def build_video(script_parts, output_path):
    """بناء الفيديو النهائي"""
    try:
        print("🎬 بدء بناء الفيديو...")
        
        if not script_parts:
            print("❌ لا يوجد نص")
            return False
        
        # مدة كل مقطع
        per_clip = max(6, MIN_DURATION / len(script_parts))
        total_duration = per_clip * len(script_parts)
        print(f"⏱️ كل مقطع: {per_clip:.2f} ثانية")
        print(f"⏱️ المدة الإجمالية: {total_duration:.2f} ثانية")
        
        clips = []
        
        for i, part in enumerate(script_parts):
            print(f"🎬 معالجة المقطع {i+1}/{len(script_parts)}")
            
            # البحث عن فيديو في Pixabay
            search_query = part[:50]  # استخدام أول 50 حرف كبحث
            videos = search_pixabay_videos(search_query, per_page=3)
            
            clip = None
            
            if videos:
                # اختيار فيديو عشوائي
                video_data = random.choice(videos)
                video_path = f"{OUTPUT_DIR}/temp_video_{i}.mp4"
                
                if download_video_from_pixabay(video_data, video_path):
                    clip = get_clip_from_video(video_path, per_clip)
            
            # إذا فشل، استخدم خلفية ملونة
            if clip is None:
                print(f"⚠️ استخدام خلفية بديلة للمقطع {i+1}")
                clip = create_fallback_clip(part, per_clip)
            
            if clip:
                clips.append(clip)
        
        if not clips:
            print("❌ لا توجد مقاطع صالحة")
            return False
        
        # دمج المقاطع
        print("🔄 دمج المقاطع...")
        video = concatenate_videoclips(clips, method="compose")
        
        # إضافة صوت خفيف
        try:
            def make_frame(t):
                return 0.05 * np.sin(2 * np.pi * 440 * t) * np.exp(-t/20)
            audio = AudioClip(make_frame, duration=total_duration)
            video = video.set_audio(audio)
        except:
            pass
        
        # حفظ الفيديو
        print("💾 حفظ الفيديو...")
        video.write_videofile(
            output_path,
            fps=FPS,
            codec="libx264",
            audio_codec="aac",
            threads=2,
            preset="fast",
            verbose=False,
            logger=None
        )
        
        if os.path.exists(output_path) and os.path.getsize(output_path) > 1024:
            size = os.path.getsize(output_path) / (1024 * 1024)
            print(f"✅ تم حفظ الفيديو: {output_path} ({size:.2f} MB)")
            return True
        
        return False
        
    except Exception as e:
        print(f"❌ خطأ في بناء الفيديو: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    try:
        print("="*60)
        print("🚀 بدء توليد الفيديو باستخدام Pixabay")
        print("="*60)
        
        # 1. اختيار موضوع
        topic = pick_topic()
        print(f"📌 الموضوع: {topic}")
        
        # 2. توليد النص
        script_text = generate_script(topic)
        print(f"📝 النص: {script_text[:100]}...")
        
        # 3. تقسيم النص
        parts = re.split(r'[\.\?\!]\s*', script_text)
        parts = [p.strip() for p in parts if len(p.strip()) > 10][:3]
        while len(parts) < 3:
            parts.append(parts[0] if parts else script_text)
        print(f"📸 أجزاء النص: {len(parts)}")
        
        # 4. بناء الفيديو
        video_path = f"{OUTPUT_DIR}/final_video.mp4"
        success = build_video(parts, video_path)
        
        if success:
            # حفظ البيانات
            with open(f"{OUTPUT_DIR}/title.txt", "w", encoding="utf-8") as f:
                f.write(f"#shorts {topic}")
            with open(f"{OUTPUT_DIR}/description.txt", "w", encoding="utf-8") as f:
                f.write(script_text + "\n\n#shorts #حقائق #معلومات #ثقافة #تعليم")
            
            print("="*60)
            print("✅ تم إنشاء الفيديو بنجاح!")
            print("="*60)
        else:
            print("❌ فشل إنشاء الفيديو")
            
    except Exception as e:
        print(f"❌ خطأ عام: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
