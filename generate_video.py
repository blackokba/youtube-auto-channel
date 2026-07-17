import random
import re
import requests
import os
import time
import json
from moviepy.editor import (
    VideoFileClip, ImageClip, concatenate_videoclips, 
    ColorClip, AudioFileClip, CompositeVideoClip,
    TextClip
)
from moviepy.audio.AudioClip import AudioClip
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import edge_tts
import asyncio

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
    """توليد قصة كاملة من العنوان فقط"""
    try:
        prompt = f"اكتب قصة قصيرة مشوقة بالعربية عن: {topic}. القصة يجب أن تكون 8-10 جمل، مثيرة ومليئة بالتفاصيل."
        url = "https://text.pollinations.ai/" + requests.utils.quote(prompt)
        r = requests.get(url, timeout=60)
        story = r.text.strip()
        
        # تنظيف النص
        story = re.sub(r'[^\w\s،\.\?\!]', '', story)
        
        if len(story) > 200:
            print(f"✅ تم توليد قصة ({len(story)} حرف)")
            return story
    except Exception as e:
        print(f"⚠️ فشل توليد القصة: {e}")
    
    # قصة افتراضية
    return f"""هل تعلم أن {topic}؟ هذه حقيقة مذهلة ستغير نظرتك للعالم. 
    هناك العديد من الأسرار المخفية حول هذا الموضوع. 
    اكتشف معنا المزيد من المعلومات المثيرة في هذا الفيديو القصير. 
    اشترك في القناة للمزيد من الحقائق المدهشة. 
    شارك هذا الفيديو مع أصدقائك لتعم الفائدة."""


async def generate_audio(text, path):
    """توليد صوت باستخدام Edge TTS"""
    voice = "ar-SA-HamedNeural"
    
    try:
        print("🔊 توليد الصوت...")
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(path)
        
        if os.path.exists(path) and os.path.getsize(path) > 1024:
            size = os.path.getsize(path) / 1024
            print(f"✅ تم توليد الصوت: {size:.1f} KB")
            return True
    except Exception as e:
        print(f"❌ فشل توليد الصوت: {e}")
    
    return False


def search_pixabay_videos(query, per_page=5):
    """البحث عن فيديوهات في Pixabay"""
    try:
        url = "https://pixabay.com/api/videos/"
        params = {
            "key": PIXABAY_API_KEY,
            "q": query,
            "per_page": per_page,
            "video_type": "all",
            "orientation": "vertical"
        }
        
        print(f"🔍 البحث عن فيديوهات: {query}")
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
        for quality in ["large", "medium", "small"]:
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


def search_pixabay_images(query, per_page=5):
    """البحث عن صور في Pixabay"""
    try:
        url = "https://pixabay.com/api/"
        params = {
            "key": PIXABAY_API_KEY,
            "q": query,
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


def create_text_overlay(text, duration, position='center'):
    """إنشاء نص متراكب على الفيديو"""
    try:
        # تقسيم النص إلى سطور
        words = text.split()
        lines = []
        current_line = []
        for word in words:
            current_line.append(word)
            if len(' '.join(current_line)) > 15:
                lines.append(' '.join(current_line))
                current_line = []
        if current_line:
            lines.append(' '.join(current_line))
        
        display_text = '\n'.join(lines)
        
        txt_clip = TextClip(
            display_text,
            fontsize=60,
            color='white',
            font='Arial',
            stroke_color='black',
            stroke_width=3,
            method='caption',
            size=(VIDEO_WIDTH - 100, None)
        ).set_duration(duration)
        
        # موقع النص
        if position == 'bottom':
            txt_clip = txt_clip.set_position(('center', VIDEO_HEIGHT - 300))
        elif position == 'top':
            txt_clip = txt_clip.set_position(('center', 100))
        else:
            txt_clip = txt_clip.set_position('center')
        
        # تأثير ظهور
        txt_clip = txt_clip.crossfadein(0.5).crossfadeout(0.5)
        
        return txt_clip
    except Exception as e:
        print(f"⚠️ فشل إنشاء النص: {e}")
        return None


def split_story_into_parts(story, n=4):
    """تقسيم القصة إلى أجزاء متساوية"""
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


def get_media_for_part(part, index):
    """الحصول على فيديو أو صورة لكل جزء"""
    # محاولة البحث عن فيديو
    video_path = f"{OUTPUT_DIR}/temp_video_{index}.mp4"
    videos = search_pixabay_videos(part[:40], per_page=3)
    
    if videos:
        video_data = random.choice(videos)
        if download_video_from_pixabay(video_data, video_path):
            return {'type': 'video', 'path': video_path}
    
    # إذا لم يوجد فيديو، ابحث عن صورة
    img_path = f"{OUTPUT_DIR}/temp_image_{index}.jpg"
    images = search_pixabay_images(part[:40], per_page=3)
    
    if images:
        image_data = random.choice(images)
        if download_image_from_pixabay(image_data, img_path):
            return {'type': 'image', 'path': img_path}
    
    # خلفية ملونة كحل أخير
    img_path = f"{OUTPUT_DIR}/fallback_{index}.jpg"
    colors = [
        (41, 128, 185), (231, 76, 60), (46, 204, 113),
        (155, 89, 182), (241, 196, 15), (230, 126, 34)
    ]
    color = colors[index % len(colors)]
    img = Image.new('RGB', (VIDEO_WIDTH, VIDEO_HEIGHT), color=color)
    img.save(img_path, 'JPEG', quality=85)
    
    return {'type': 'image', 'path': img_path}


def create_clip_from_media(media, duration, text):
    """إنشاء مقطع فيديو من وسيط"""
    try:
        if media['type'] == 'video':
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
            img = Image.open(media['path'])
            img = img.resize((VIDEO_WIDTH, VIDEO_HEIGHT), Image.Resampling.LANCZOS)
            temp_path = media['path'].replace('.jpg', '_resized.jpg')
            img.save(temp_path, 'JPEG', quality=85)
            clip = ImageClip(temp_path).set_duration(duration)
        
        # تأثير تكبير بطيء
        def resize_func(t):
            scale = 1.0 + 0.04 * (t / duration)
            return scale
        
        clip = clip.resize(resize_func)
        clip = clip.set_position('center')
        
        # إضافة نص
        if text:
            txt_clip = create_text_overlay(text[:100], duration, 'bottom')
            if txt_clip:
                clip = CompositeVideoClip([clip, txt_clip])
        
        return clip
        
    except Exception as e:
        print(f"⚠️ خطأ في إنشاء المقطع: {e}")
        return None


def build_video(parts, audio_path, output_path):
    """بناء الفيديو النهائي"""
    try:
        print("🎬 بدء بناء الفيديو...")
        
        if not parts:
            print("❌ لا توجد أجزاء")
            return False
        
        # تحميل الصوت
        audio = None
        if os.path.exists(audio_path) and os.path.getsize(audio_path) > 1024:
            try:
                audio = AudioFileClip(audio_path)
                total_duration = audio.duration
                print(f"🎵 مدة الصوت: {total_duration:.2f} ثانية")
            except Exception as e:
                print(f"⚠️ خطأ في تحميل الصوت: {e}")
                total_duration = max(MIN_DURATION, len(parts) * 5)
        else:
            print("⚠️ لا يوجد صوت، استخدام مدة افتراضية")
            total_duration = max(MIN_DURATION, len(parts) * 5)
        
        # مدة كل جزء
        per_part = max(5, total_duration / len(parts))
        print(f"⏱️ كل جزء: {per_part:.2f} ثانية")
        
        # إنشاء المقاطع
        clips = []
        for i, part in enumerate(parts):
            print(f"🎬 معالجة الجزء {i+1}/{len(parts)}")
            
            media = get_media_for_part(part, i)
            clip = create_clip_from_media(media, per_part, part)
            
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
        print("💾 حفظ الفيديو...")
        video.write_videofile(
            output_path,
            fps=FPS,
            codec="libx264",
            audio_codec="aac" if audio else None,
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


async def main_async():
    """الوظيفة الرئيسية غير المتزامنة"""
    try:
        print("="*60)
        print("🚀 بدء توليد الفيديو مع قصص وصور حقيقية")
        print("="*60)
        
        # 1. اختيار موضوع
        topic = pick_topic()
        print(f"📌 الموضوع: {topic}")
        
        # 2. توليد قصة
        story = generate_story(topic)
        print(f"📝 القصة: {story[:100]}...")
        print(f"📝 طول القصة: {len(story)} حرف")
        
        # 3. توليد الصوت
        audio_path = f"{OUTPUT_DIR}/voice.mp3"
        audio_success = await generate_audio(story, audio_path)
        
        if not audio_success:
            print("⚠️ فشل توليد الصوت، لكننا نستمر...")
        
        # 4. تقسيم القصة
        parts = split_story_into_parts(story, 4)
        print(f"📸 أجزاء القصة: {len(parts)}")
        
        # 5. بناء الفيديو
        video_path = f"{OUTPUT_DIR}/final_video.mp4"
        success = build_video(parts, audio_path, video_path)
        
        if success:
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
            print("❌ فشل إنشاء الفيديو")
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
