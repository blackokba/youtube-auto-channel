import random
import re
import requests
import os
import time
import json
import asyncio
from moviepy.editor import (
    VideoFileClip, ImageClip, concatenate_videoclips, 
    ColorClip, AudioFileClip, CompositeVideoClip,
    TextClip, vfx
)
from moviepy.audio.AudioClip import AudioClip
from PIL import Image, ImageDraw, ImageFont
import numpy as np

OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
FPS = 24
MIN_DURATION = 25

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


def generate_story(topic):
    """توليد قصة قصيرة من العنوان فقط"""
    try:
        # طلب مختصر للحصول على قصة قصيرة
        prompt = f"اكتب قصة قصيرة جداً بالعربية عن: {topic}. 4 جمل فقط، مثيرة ومفيدة."
        url = "https://text.pollinations.ai/" + requests.utils.quote(prompt)
        r = requests.get(url, timeout=60)
        story = r.text.strip()
        
        # تنظيف النص
        story = re.sub(r'[^\w\s،\.\?\!]', '', story)
        
        if len(story) > 50:
            print(f"✅ تم توليد قصة ({len(story)} حرف)")
            return story
    except Exception as e:
        print(f"⚠️ فشل توليد القصة: {e}")
    
    # قصة افتراضية قصيرة
    return f"""هل تعلم أن {topic}؟ 
    هذه حقيقة مذهلة ستغير نظرتك للعالم. 
    اكتشف المزيد من المعلومات المثيرة. 
    اشترك في القناة للمزيد من الحقائق المدهشة."""


async def generate_audio(text, path, max_retries=3):
    """توليد الصوت باستخدام Edge TTS مع إعادة المحاولة"""
    voice = "ar-SA-HamedNeural"
    
    for attempt in range(max_retries):
        try:
            print(f"🔊 محاولة توليد الصوت {attempt+1}/{max_retries}...")
            communicate = edge_tts.Communicate(text, voice)
            await communicate.save(path)
            
            if os.path.exists(path) and os.path.getsize(path) > 1024:
                size = os.path.getsize(path) / 1024
                print(f"✅ تم توليد الصوت: {size:.1f} KB")
                return True
        except Exception as e:
            print(f"❌ فشل Edge TTS: {e}")
            await asyncio.sleep(2)
    
    # إنشاء صوت افتراضي (نبضات بسيطة)
    print("🔊 إنشاء صوت افتراضي...")
    try:
        duration = max(20, len(text) * 0.3)
        def make_frame(t):
            freq = 440 + 50 * (t / duration)
            return 0.1 * np.sin(2 * np.pi * freq * t) * np.exp(-t/30)
        
        audio = AudioClip(make_frame, duration=duration)
        audio.write_audiofile(path, fps=44100, verbose=False, logger=None)
        
        if os.path.exists(path) and os.path.getsize(path) > 1024:
            print(f"✅ تم إنشاء صوت افتراضي: {duration:.1f} ثانية")
            return True
    except Exception as e:
        print(f"❌ فشل إنشاء صوت افتراضي: {e}")
    
    return False


def search_pixabay_videos(query, per_page=3):
    """البحث عن فيديوهات في Pixabay"""
    try:
        url = "https://pixabay.com/api/videos/"
        params = {
            "key": PIXABAY_API_KEY,
            "q": query[:50],  # تقليل طول البحث
            "per_page": per_page,
            "video_type": "all",
            "orientation": "vertical"
        }
        
        print(f"🔍 البحث عن فيديوهات: {query[:30]}...")
        response = requests.get(url, params=params, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            videos = data.get("hits", [])
            print(f"✅ تم العثور على {len(videos)} فيديو")
            return videos
    except Exception as e:
        print(f"⚠️ فشل البحث: {e}")
    
    return []


def download_video_from_pixabay(video_data, output_path):
    """تحميل فيديو من Pixabay"""
    try:
        video_files = video_data.get("videos", {})
        
        # اختيار أفضل جودة
        video_url = None
        for quality in ["medium", "small", "large"]:
            if quality in video_files:
                video_url = video_files[quality].get("url")
                if video_url:
                    break
        
        if not video_url:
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
    except Exception as e:
        print(f"❌ فشل التحميل: {e}")
    
    return False


def search_pixabay_images(query, per_page=3):
    """البحث عن صور في Pixabay"""
    try:
        url = "https://pixabay.com/api/"
        params = {
            "key": PIXABAY_API_KEY,
            "q": query[:50],
            "per_page": per_page,
            "image_type": "photo",
            "orientation": "vertical"
        }
        
        response = requests.get(url, params=params, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            images = data.get("hits", [])
            print(f"✅ تم العثور على {len(images)} صورة")
            return images
    except Exception as e:
        print(f"⚠️ فشل البحث عن صور: {e}")
    
    return []


def download_image_from_pixabay(image_data, output_path):
    """تحميل صورة من Pixabay"""
    try:
        image_url = image_data.get("largeImageURL") or image_data.get("webformatURL")
        
        if not image_url:
            return False
        
        response = requests.get(image_url, timeout=30)
        
        if response.status_code == 200:
            with open(output_path, 'wb') as f:
                f.write(response.content)
            
            if os.path.exists(output_path) and os.path.getsize(output_path) > 1024:
                print(f"✅ تم تحميل الصورة")
                return True
    except Exception as e:
        print(f"❌ فشل تحميل الصورة: {e}")
    
    return False


def create_text_overlay(text, duration):
    """إنشاء نص متراكب على الفيديو"""
    try:
        # تقسيم النص إلى سطور
        words = text.split()
        lines = []
        current_line = []
        for word in words:
            current_line.append(word)
            if len(' '.join(current_line)) > 12:
                lines.append(' '.join(current_line))
                current_line = []
        if current_line:
            lines.append(' '.join(current_line))
        
        display_text = '\n'.join(lines)
        
        txt_clip = TextClip(
            display_text,
            fontsize=50,
            color='white',
            font='Arial',
            stroke_color='black',
            stroke_width=2,
            method='caption',
            size=(VIDEO_WIDTH - 80, None)
        ).set_duration(duration)
        
        # وضع النص في الأسفل
        txt_clip = txt_clip.set_position(('center', VIDEO_HEIGHT - 250))
        
        # تأثير ظهور
        txt_clip = txt_clip.crossfadein(0.5).crossfadeout(0.5)
        
        return txt_clip
    except Exception as e:
        print(f"⚠️ فشل إنشاء النص: {e}")
        return None


def split_story(story, n=3):
    """تقسيم القصة إلى أجزاء"""
    # تقسيم حسب الجمل
    sentences = re.split(r'[\.\?\!]\s*', story)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 5]
    
    if len(sentences) < n:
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


def get_media(part, index):
    """الحصول على فيديو أو صورة لكل جزء"""
    # البحث عن فيديو
    video_path = f"{OUTPUT_DIR}/temp_video_{index}.mp4"
    videos = search_pixabay_videos(part[:30], per_page=2)
    
    if videos:
        video_data = random.choice(videos)
        if download_video_from_pixabay(video_data, video_path):
            return {'type': 'video', 'path': video_path}
    
    # البحث عن صورة
    img_path = f"{OUTPUT_DIR}/temp_image_{index}.jpg"
    images = search_pixabay_images(part[:30], per_page=2)
    
    if images:
        image_data = random.choice(images)
        if download_image_from_pixabay(image_data, img_path):
            return {'type': 'image', 'path': img_path}
    
    # خلفية ملونة (حل أخير)
    img_path = f"{OUTPUT_DIR}/fallback_{index}.jpg"
    colors = [
        (41, 128, 185), (231, 76, 60), (46, 204, 113),
        (155, 89, 182), (241, 196, 15), (230, 126, 34)
    ]
    color = colors[index % len(colors)]
    
    try:
        img = Image.new('RGB', (VIDEO_WIDTH, VIDEO_HEIGHT), color=color)
        draw = ImageDraw.Draw(img)
        
        # إضافة بعض الأشكال
        for _ in range(3):
            x = random.randint(100, VIDEO_WIDTH-100)
            y = random.randint(100, VIDEO_HEIGHT-100)
            r = random.randint(100, 300)
            draw.ellipse([x-r, y-r, x+r, y+r], fill=(255, 255, 255, 50))
        
        img.save(img_path, 'JPEG', quality=85)
        return {'type': 'image', 'path': img_path}
    except:
        return None


def create_clip(media, duration, text):
    """إنشاء مقطع فيديو من وسيط"""
    try:
        if media is None:
            # خلفية سوداء
            clip = ColorClip(size=(VIDEO_WIDTH, VIDEO_HEIGHT), color=(0, 0, 0), duration=duration)
        elif media['type'] == 'video':
            clip = VideoFileClip(media['path'])
            
            if clip.duration > duration:
                start = random.uniform(0, clip.duration - duration)
                clip = clip.subclip(start, start + duration)
            elif clip.duration < duration:
                from moviepy.video.VideoClip import concatenate_videoclips
                repeats = int(duration / clip.duration) + 1
                clip = concatenate_videoclips([clip] * repeats)
                clip = clip.subclip(0, duration)
            
            clip = clip.resize((VIDEO_WIDTH, VIDEO_HEIGHT))
        
        else:  # image
            # استخدام Resampling.LANCZOS بدلاً من ANTIALIAS
            img = Image.open(media['path'])
            img = img.resize((VIDEO_WIDTH, VIDEO_HEIGHT), Image.Resampling.LANCZOS)
            temp_path = media['path'].replace('.jpg', '_resized.jpg')
            img.save(temp_path, 'JPEG', quality=85)
            clip = ImageClip(temp_path).set_duration(duration)
        
        # تأثير تكبير بطيء (Ken Burns)
        def resize_func(t):
            scale = 1.0 + 0.03 * (t / duration)
            return scale
        
        clip = clip.resize(resize_func)
        clip = clip.set_position('center')
        
        # إضافة نص في الأسفل
        txt_clip = create_text_overlay(text, duration)
        if txt_clip:
            clip = CompositeVideoClip([clip, txt_clip])
        
        return clip
        
    except Exception as e:
        print(f"⚠️ خطأ في إنشاء المقطع: {e}")
        # خلفية سوداء مع نص
        clip = ColorClip(size=(VIDEO_WIDTH, VIDEO_HEIGHT), color=(0, 0, 0), duration=duration)
        txt_clip = create_text_overlay(text, duration)
        if txt_clip:
            clip = CompositeVideoClip([clip, txt_clip])
        return clip


async def main_async():
    """الوظيفة الرئيسية"""
    try:
        print("="*60)
        print("🚀 بدء توليد الفيديو مع قصص وصور حقيقية")
        print("="*60)
        
        # 1. اختيار موضوع
        topic = pick_topic()
        print(f"📌 الموضوع: {topic}")
        
        # 2. توليد قصة قصيرة
        story = generate_story(topic)
        print(f"📝 القصة: {story[:100]}...")
        print(f"📝 طول القصة: {len(story)} حرف")
        
        # 3. توليد الصوت
        audio_path = f"{OUTPUT_DIR}/voice.mp3"
        audio_success = await generate_audio(story, audio_path)
        
        if not audio_success:
            print("⚠️ فشل توليد الصوت، استخدام صوت افتراضي...")
        
        # 4. تقسيم القصة
        parts = split_story(story, 3)
        print(f"📸 أجزاء القصة: {len(parts)}")
        for i, p in enumerate(parts):
            print(f"  جزء {i+1}: {p[:50]}...")
        
        # 5. الحصول على وسائط لكل جزء
        media_list = []
        for i, part in enumerate(parts):
            print(f"🎬 الحصول على وسيط للجزء {i+1}/{len(parts)}...")
            media = get_media(part, i)
            media_list.append(media)
        
        # 6. بناء الفيديو
        print("🎬 بدء بناء الفيديو...")
        
        # تحميل الصوت أو إنشاء مدة
        audio = None
        if os.path.exists(audio_path) and os.path.getsize(audio_path) > 1024:
            try:
                audio = AudioFileClip(audio_path)
                total_duration = audio.duration
                print(f"🎵 مدة الصوت: {total_duration:.2f} ثانية")
            except:
                total_duration = max(MIN_DURATION, len(parts) * 6)
        else:
            total_duration = max(MIN_DURATION, len(parts) * 6)
            print(f"⏱️ مدة افتراضية: {total_duration:.2f} ثانية")
        
        per_part = max(5, total_duration / len(parts))
        print(f"⏱️ كل جزء: {per_part:.2f} ثانية")
        
        # إنشاء المقاطع
        clips = []
        for i, (part, media) in enumerate(zip(parts, media_list)):
            print(f"🎬 إنشاء مقطع {i+1}/{len(parts)}")
            clip = create_clip(media, per_part, part)
            if clip:
                clips.append(clip)
        
        if not clips:
            print("❌ لا توجد مقاطع صالحة")
            return False
        
        # دمج المقاطع
        print("🔄 دمج المقاطع...")
        video = concatenate_videoclips(clips, method="compose")
        
        # إضافة الصوت
        if audio:
            if audio.duration > video.duration:
                audio = audio.subclip(0, video.duration)
            elif audio.duration < video.duration:
                from moviepy.audio.AudioClip import concatenate_audioclips
                repeats = int(video.duration / audio.duration) + 1
                audio = concatenate_audioclips([audio] * repeats)
                audio = audio.subclip(0, video.duration)
            video = video.set_audio(audio)
        
        # حفظ الفيديو
        video_path = f"{OUTPUT_DIR}/final_video.mp4"
        print("💾 حفظ الفيديو...")
        video.write_videofile(
            video_path,
            fps=FPS,
            codec="libx264",
            audio_codec="aac" if audio else None,
            threads=2,
            preset="fast",
            verbose=False,
            logger=None
        )
        
        if os.path.exists(video_path) and os.path.getsize(video_path) > 1024:
            size = os.path.getsize(video_path) / (1024 * 1024)
            print(f"✅ تم حفظ الفيديو: {video_path} ({size:.2f} MB)")
            
            # حفظ البيانات
            with open(f"{OUTPUT_DIR}/title.txt", "w", encoding="utf-8") as f:
                f.write(f"#shorts {topic}")
            with open(f"{OUTPUT_DIR}/description.txt", "w", encoding="utf-8") as f:
                f.write(story + "\n\n#shorts #قصة #حقائق #معلومات #ثقافة #تعليم")
            
            print("="*60)
            print("✅ تم إنشاء الفيديو بنجاح!")
            print("="*60)
            return True
        else:
            print("❌ فشل حفظ الفيديو")
            return False
            
    except Exception as e:
        print(f"❌ خطأ عام: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """تشغيل الوظيفة الرئيسية"""
    success = asyncio.run(main_async())
    return success


if __name__ == "__main__":
    main()
