import random
import re
import requests
import os
import time
import json
import asyncio
import edge_tts
from moviepy.editor import (
    VideoFileClip, ImageClip, concatenate_videoclips, 
    ColorClip, AudioFileClip, CompositeVideoClip
)
from moviepy.audio.AudioClip import AudioClip
from PIL import Image, ImageDraw, ImageFont
import numpy as np

OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ✅ إعدادات الفيديو العادي (أفقي 16:9)
VIDEO_WIDTH = 1920
VIDEO_HEIGHT = 1080
FPS = 24

# ✅ مدة الفيديو: بين 60 ثانية و 15 دقيقة
MIN_DURATION = 60   # دقيقة واحدة كحد أدنى
MAX_DURATION = 900  # 15 دقيقة كحد أقصى

PIXABAY_API_KEY = "56737680-910ae18f96341e420dd4faaec"


def pick_topic():
    try:
        with open("topics.txt", "r", encoding="utf-8") as f:
            topics = [line.strip() for line in f if line.strip()]
        return random.choice(topics) if topics else "حقائق مذهلة"
    except:
        return "حقائق مذهلة"


def generate_story(topic):
    """توليد قصة طويلة (مناسبة لفيديو عادي)"""
    try:
        prompt = f"اكتب قصة طويلة ومفصلة بالعربية عن: {topic}. القصة يجب أن تكون 15-20 جملة، مثيرة وغنية بالمعلومات."
        url = "https://text.pollinations.ai/" + requests.utils.quote(prompt)
        r = requests.get(url, timeout=90)
        story = r.text.strip()
        story = re.sub(r'[^\w\s،\.\?\!]', '', story)
        if len(story) > 200:
            print(f"✅ تم توليد قصة ({len(story)} حرف)")
            return story
    except Exception as e:
        print(f"⚠️ فشل توليد القصة: {e}")
    
    # قصة أطول للفيديوهات العادية
    return f"""هل تعلم أن {topic}؟ 
    هذه حقيقة مذهلة ستغير نظرتك للعالم. 
    هناك العديد من الأسرار المخفية حول هذا الموضوع. 
    في هذا الفيديو، سنستكشف كل التفاصيل المثيرة. 
    تابع معنا حتى النهاية لتكتشف كل شيء. 
    لا تنسى مشاركة هذا الفيديو مع أصدقائك. 
    اشترك في القناة للمزيد من المحتوى المميز."""


def draw_text_on_image(text, image_path, output_path):
    """رسم نص على الصورة"""
    try:
        img = Image.open(image_path)
        draw = ImageDraw.Draw(img)
        
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 60)
        except:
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
        
        # موقع النص في الأسفل
        y_position = VIDEO_HEIGHT - 250 - (len(lines) * 55)
        
        for line in lines:
            bbox = draw.textbbox((0, 0), line, font=font)
            text_width = bbox[2] - bbox[0]
            x_position = (VIDEO_WIDTH - text_width) // 2
            
            # ظل النص
            draw.text((x_position+3, y_position+3), line, fill=(0, 0, 0), font=font)
            # النص الأساسي
            draw.text((x_position, y_position), line, fill=(255, 255, 255), font=font)
            y_position += 55
        
        img.save(output_path, 'JPEG', quality=85)
        return output_path
    except Exception as e:
        print(f"⚠️ فشل رسم النص: {e}")
        return image_path


def create_image_with_text(text, color, output_path):
    """إنشاء صورة مع نص"""
    img = Image.new('RGB', (VIDEO_WIDTH, VIDEO_HEIGHT), color=color)
    draw = ImageDraw.Draw(img)
    
    # أشكال زخرفية
    for _ in range(5):
        x = random.randint(100, VIDEO_WIDTH-100)
        y = random.randint(100, VIDEO_HEIGHT-100)
        r = random.randint(100, 400)
        draw.ellipse([x-r, y-r, x+r, y+r], fill=(255, 255, 255, 30))
    
    img.save(output_path, 'JPEG', quality=85)
    return draw_text_on_image(text, output_path, output_path)


async def generate_audio(text, path):
    """توليد الصوت"""
    voice = "ar-SA-HamedNeural"
    
    try:
        print("🔊 توليد الصوت...")
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(path)
        if os.path.exists(path) and os.path.getsize(path) > 1024:
            print("✅ تم توليد الصوت")
            return True
    except Exception as e:
        print(f"❌ فشل الصوت: {e}")
    
    # صوت افتراضي (طويل بما يكفي للفيديو العادي)
    try:
        duration = max(MIN_DURATION, min(MAX_DURATION, len(text) * 0.3))
        print(f"🔊 إنشاء صوت افتراضي: {duration:.1f} ثانية")
        
        def make_frame(t):
            freq = 440 + 50 * (t / duration)
            return 0.1 * np.sin(2 * np.pi * freq * t) * np.exp(-t/30)
        
        audio = AudioClip(make_frame, duration=duration)
        audio.write_audiofile(path, fps=44100, verbose=False, logger=None)
        print(f"✅ صوت افتراضي: {duration:.1f} ثانية")
        return True
    except Exception as e:
        print(f"❌ فشل الصوت الافتراضي: {e}")
    
    return False


def search_pixabay(query, media_type='video'):
    """البحث في Pixabay"""
    try:
        if media_type == 'video':
            url = "https://pixabay.com/api/videos/"
        else:
            url = "https://pixabay.com/api/"
        
        params = {
            "key": PIXABAY_API_KEY,
            "q": query[:40],
            "per_page": 3,
            "orientation": "horizontal"  # ✅ أفقي للفيديو العادي
        }
        
        response = requests.get(url, params=params, timeout=20)
        if response.status_code == 200:
            data = response.json()
            hits = data.get("hits", [])
            if hits:
                print(f"✅ تم العثور على {len(hits)} وسيط")
                return hits
    except Exception as e:
        print(f"⚠️ فشل البحث: {e}")
    
    return []


def download_media(item, output_path, media_type='video'):
    """تحميل وسيط من Pixabay"""
    try:
        if media_type == 'video':
            files = item.get("videos", {})
            for quality in ["medium", "small", "large"]:
                if quality in files:
                    url = files[quality].get("url")
                    if url:
                        break
        else:
            url = item.get("largeImageURL") or item.get("webformatURL")
        
        if not url:
            return False
        
        response = requests.get(url, stream=True, timeout=60)
        if response.status_code == 200:
            with open(output_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
            return True
    except:
        pass
    
    return False


def get_media_for_part(part, index):
    """الحصول على وسيط لكل جزء"""
    colors = [
        (41, 128, 185), (231, 76, 60), (46, 204, 113), 
        (155, 89, 182), (241, 196, 15), (230, 126, 34)
    ]
    
    # محاولة الحصول على فيديو
    video_path = f"{OUTPUT_DIR}/temp_video_{index}.mp4"
    videos = search_pixabay(part, 'video')
    if videos:
        for video in videos[:3]:  # جرب أول 3 فيديوهات
            if download_media(video, video_path, 'video'):
                return {'type': 'video', 'path': video_path}
    
    # محاولة الحصول على صورة
    img_path = f"{OUTPUT_DIR}/temp_image_{index}.jpg"
    images = search_pixabay(part, 'image')
    if images:
        for image in images[:3]:
            if download_media(image, img_path, 'image'):
                return {'type': 'image', 'path': img_path}
    
    # خلفية ملونة مع نص
    img_path = f"{OUTPUT_DIR}/fallback_{index}.jpg"
    color = colors[index % len(colors)]
    return {'type': 'image', 'path': create_image_with_text(part, color, img_path)}


def create_clip(media, duration, text):
    """إنشاء مقطع فيديو"""
    try:
        if media['type'] == 'video':
            clip = VideoFileClip(media['path'])
            if clip.duration > duration:
                start = random.uniform(0, max(0, clip.duration - duration))
                clip = clip.subclip(start, start + duration)
            elif clip.duration < duration:
                from moviepy.video.VideoClip import concatenate_videoclips
                repeats = int(duration / clip.duration) + 1
                clip = concatenate_videoclips([clip] * repeats)
                clip = clip.subclip(0, duration)
            clip = clip.resize((VIDEO_WIDTH, VIDEO_HEIGHT))
        
        else:  # image
            img = Image.open(media['path'])
            img = img.resize((VIDEO_WIDTH, VIDEO_HEIGHT), Image.Resampling.LANCZOS)
            temp_path = media['path'].replace('.jpg', '_resized.jpg')
            img.save(temp_path, 'JPEG', quality=85)
            clip = ImageClip(temp_path).set_duration(duration)
        
        # تأثير تكبير بطيء (Ken Burns)
        def resize_func(t):
            return 1.0 + 0.03 * (t / duration)
        clip = clip.resize(resize_func).set_position('center')
        
        return clip
        
    except Exception as e:
        print(f"⚠️ خطأ في المقطع: {e}")
        return ColorClip(size=(VIDEO_WIDTH, VIDEO_HEIGHT), color=(0, 0, 0), duration=duration)


def split_story(story, n=6):
    """تقسيم القصة إلى أجزاء"""
    sentences = re.split(r'[\.\?\!]\s*', story)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 5]
    
    while len(sentences) < n:
        sentences.append(sentences[0] if sentences else story)
    
    parts = []
    per_part = max(1, len(sentences) // n)
    for i in range(n):
        start = i * per_part
        end = (i + 1) * per_part if i < n-1 else len(sentences)
        part = '. '.join(sentences[start:end])
        parts.append(part if part else sentences[0])
    
    return parts


async def main_async():
    try:
        print("="*60)
        print("🚀 بدء توليد فيديو عادي (حتى 15 دقيقة)")
        print("="*60)
        
        topic = pick_topic()
        print(f"📌 الموضوع: {topic}")
        
        # توليد قصة طويلة
        story = generate_story(topic)
        print(f"📝 القصة: {story[:150]}...")
        print(f"📝 طول القصة: {len(story)} حرف")
        
        # توليد الصوت
        audio_path = f"{OUTPUT_DIR}/voice.mp3"
        audio_success = await generate_audio(story, audio_path)
        
        # تحديد مدة الصوت
        audio_duration = MIN_DURATION
        if os.path.exists(audio_path) and os.path.getsize(audio_path) > 1024:
            try:
                audio = AudioFileClip(audio_path)
                audio_duration = min(MAX_DURATION, max(MIN_DURATION, audio.duration))
                print(f"🎵 مدة الصوت: {audio_duration:.2f} ثانية")
            except:
                audio_duration = MIN_DURATION
        else:
            audio_duration = MIN_DURATION
            print(f"🎵 مدة افتراضية: {audio_duration:.2f} ثانية")
        
        # تقسيم القصة
        num_parts = max(4, int(audio_duration / 8))  # كل 8 ثواني جزء
        parts = split_story(story, min(num_parts, 10))  # حد أقصى 10 أجزاء
        print(f"📸 أجزاء: {len(parts)}")
        
        # حساب مدة كل جزء
        per_part = max(5, audio_duration / len(parts))
        total_duration = per_part * len(parts)
        print(f"⏱️ كل جزء: {per_part:.2f} ثانية")
        print(f"⏱️ المدة الإجمالية: {total_duration:.2f} ثانية")
        
        # الحصول على وسائط
        media_list = []
        for i, part in enumerate(parts):
            print(f"🎬 وسيط {i+1}/{len(parts)}...")
            media_list.append(get_media_for_part(part, i))
        
        # إنشاء المقاطع
        print("🎬 بناء الفيديو...")
        clips = []
        for i, (part, media) in enumerate(zip(parts, media_list)):
            print(f"🎬 مقطع {i+1}/{len(parts)}")
            clip = create_clip(media, per_part, part)
            clips.append(clip)
        
        if not clips:
            print("❌ لا توجد مقاطع")
            return False
        
        # دمج المقاطع
        video = concatenate_videoclips(clips, method="compose")
        
        # إضافة الصوت
        if os.path.exists(audio_path) and os.path.getsize(audio_path) > 1024:
            try:
                audio = AudioFileClip(audio_path)
                if audio.duration > video.duration:
                    audio = audio.subclip(0, video.duration)
                elif audio.duration < video.duration:
                    from moviepy.audio.AudioClip import concatenate_audioclips
                    repeats = int(video.duration / audio.duration) + 1
                    audio = concatenate_audioclips([audio] * repeats)
                    audio = audio.subclip(0, video.duration)
                video = video.set_audio(audio)
            except:
                pass
        
        # حفظ الفيديو
        video_path = f"{OUTPUT_DIR}/final_video.mp4"
        print("💾 حفظ الفيديو...")
        video.write_videofile(
            video_path,
            fps=FPS,
            codec="libx264",
            audio_codec="aac",
            threads=2,
            preset="medium",
            verbose=False,
            logger=None
        )
        
        if os.path.exists(video_path) and os.path.getsize(video_path) > 1024:
            size = os.path.getsize(video_path) / (1024 * 1024)
            print(f"✅ تم حفظ الفيديو: {video_path} ({size:.2f} MB)")
            
            # عرض المدة الفعلية
            try:
                video_check = VideoFileClip(video_path)
                actual_duration = video_check.duration
                minutes = int(actual_duration // 60)
                seconds = int(actual_duration % 60)
                print(f"⏱️ المدة الفعلية: {minutes} دقيقة و {seconds} ثانية")
                video_check.close()
            except:
                pass
            
            # حفظ البيانات
            with open(f"{OUTPUT_DIR}/title.txt", "w", encoding="utf-8") as f:
                f.write(f"{topic} | قصة مذهلة")
            with open(f"{OUTPUT_DIR}/description.txt", "w", encoding="utf-8") as f:
                f.write(story + "\n\n#قصة #حقائق #معلومات #ثقافة #تعليم")
            
            print("="*60)
            print("✅ تم إنشاء الفيديو بنجاح!")
            return True
        
        return False
        
    except Exception as e:
        print(f"❌ خطأ: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    success = asyncio.run(main_async())
    return success


if __name__ == "__main__":
    main()
