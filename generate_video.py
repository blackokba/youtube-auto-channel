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
    vfx, TextClip, transitions
)
from moviepy.audio.AudioClip import AudioClip
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import numpy as np
from gtts import gTTS

OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ✅ إعدادات Shorts (عمودي)
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
FPS = 30
MAX_DURATION = 58  # أقل من 60 ثانية لـ YouTube Shorts
MIN_DURATION = 15

PIXABAY_API_KEY = "56737680-910ae18f96341e420dd4faaec"


def pick_topic():
    try:
        with open("topics.txt", "r", encoding="utf-8") as f:
            topics = [line.strip() for line in f if line.strip()]
        return random.choice(topics) if topics else "حقائق مذهلة"
    except:
        return "حقائق مذهلة"


def generate_story(topic):
    """توليد قصة قصيرة لـ Shorts"""
    try:
        prompt = f"اكتب 5-6 جمل قصيرة ومثيرة بالعربية عن: {topic}. كل جملة لا تتجاوز 10 كلمات."
        url = "https://text.pollinations.ai/" + requests.utils.quote(prompt)
        r = requests.get(url, timeout=60)
        story = r.text.strip()
        story = re.sub(r'[^\w\s،\.\?\!]', '', story)
        if len(story) > 50:
            return story
    except:
        pass
    
    return f"""هل تعلم أن {topic}؟ 
    هذه حقيقة مذهلة ستغير نظرتك للعالم. 
    اكتشف المزيد من المعلومات المثيرة. 
    اشترك في القناة للمزيد من الحقائق المدهشة."""


def generate_audio_clear(text, path):
    """✅ توليد صوت واضح باستخدام gTTS"""
    try:
        print("🔊 توليد صوت واضح...")
        tts = gTTS(text=text, lang='ar', slow=False)
        tts.save(path)
        
        if os.path.exists(path) and os.path.getsize(path) > 1024:
            # تحسين جودة الصوت (رفع التردد)
            from moviepy.audio.io.AudioFileClip import AudioFileClip
            audio = AudioFileClip(path)
            audio = audio.set_fps(44100)
            audio.write_audiofile(path, fps=44100, verbose=False, logger=None)
            print(f"✅ تم توليد صوت واضح")
            return True
    except Exception as e:
        print(f"❌ فشل توليد الصوت: {e}")
    
    return False


async def generate_audio(text, path):
    """توليد الصوت بأفضل جودة"""
    
    # المحاولة 1: gTTS (أفضل جودة)
    if generate_audio_clear(text, path):
        return True
    
    # المحاولة 2: Edge TTS
    try:
        import edge_tts
        print("🔊 محاولة Edge TTS...")
        communicate = edge_tts.Communicate(text, "ar-SA-HamedNeural")
        await communicate.save(path)
        if os.path.exists(path) and os.path.getsize(path) > 1024:
            print("✅ تم توليد الصوت باستخدام Edge TTS")
            return True
    except:
        pass
    
    return False


def enhance_image(image_path, output_path):
    """✅ تحسين جودة الصورة"""
    try:
        img = Image.open(image_path)
        
        # زيادة التباين
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(1.2)
        
        # زيادة الحدة
        img = img.filter(ImageFilter.SHARPEN)
        
        # تغيير الحجم
        img = img.resize((VIDEO_WIDTH, VIDEO_HEIGHT), Image.Resampling.LANCZOS)
        
        img.save(output_path, 'JPEG', quality=92)
        return output_path
    except:
        return image_path


def create_professional_background(text, color, output_path):
    """✅ إنشاء خلفية احترافية مع نص"""
    # تدرج لوني
    img = Image.new('RGB', (VIDEO_WIDTH, VIDEO_HEIGHT), color=color)
    draw = ImageDraw.Draw(img)
    
    # أشكال هندسية احترافية
    shapes = [
        (100, 100, 400, 400, (255, 255, 255, 20)),
        (600, 300, 900, 700, (255, 255, 255, 15)),
        (200, 1200, 600, 1600, (255, 255, 255, 25)),
        (700, 1400, 1000, 1800, (255, 255, 255, 10))
    ]
    
    for x1, y1, x2, y2, fill_color in shapes:
        draw.ellipse([x1, y1, x2, y2], fill=fill_color)
    
    # إضافة نص جميل
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 70)
    except:
        font = ImageFont.load_default()
    
    # تقسيم النص
    words = text.split()
    lines = []
    current_line = []
    for word in words:
        current_line.append(word)
        if len(' '.join(current_line)) > 10:
            lines.append(' '.join(current_line))
            current_line = []
    if current_line:
        lines.append(' '.join(current_line))
    
    # رسم النص في المنتصف
    y_position = (VIDEO_HEIGHT - len(lines) * 80) // 2
    for line in lines:
        try:
            bbox = draw.textbbox((0, 0), line, font=font)
            text_width = bbox[2] - bbox[0]
            x_position = (VIDEO_WIDTH - text_width) // 2
        except:
            x_position = 100
        
        # ظل النص (تأثير ثلاثي الأبعاد)
        for offset in [(3, 3), (2, 2), (1, 1)]:
            draw.text((x_position + offset[0], y_position + offset[1]), 
                     line, fill=(0, 0, 0, 128), font=font)
        draw.text((x_position, y_position), line, fill=(255, 255, 255), font=font)
        y_position += 80
    
    img.save(output_path, 'JPEG', quality=92)
    return output_path


def search_pixabay_media(query, media_type='video'):
    """✅ البحث في Pixabay"""
    try:
        if media_type == 'video':
            url = "https://pixabay.com/api/videos/"
        else:
            url = "https://pixabay.com/api/"
        
        params = {
            "key": PIXABAY_API_KEY,
            "q": query[:40],
            "per_page": 5,
            "orientation": "vertical"  # ✅ عمودي لـ Shorts
        }
        
        response = requests.get(url, params=params, timeout=20)
        if response.status_code == 200:
            data = response.json()
            hits = data.get("hits", [])
            if hits:
                return hits
    except:
        pass
    
    return []


def download_media(item, output_path, media_type='video'):
    """تحميل الوسيط"""
    try:
        if media_type == 'video':
            files = item.get("videos", {})
            for quality in ["medium", "large", "small"]:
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
    """✅ الحصول على وسيط بجودة عالية"""
    colors = [
        (41, 128, 185), (231, 76, 60), (46, 204, 113),
        (155, 89, 182), (241, 196, 15), (230, 126, 34),
        (52, 152, 219), (26, 188, 156), (142, 68, 173)
    ]
    
    # 1. محاولة الحصول على فيديو
    video_path = f"{OUTPUT_DIR}/temp_video_{index}.mp4"
    videos = search_pixabay_media(part, 'video')
    for video in videos:
        if download_media(video, video_path, 'video'):
            return {'type': 'video', 'path': video_path}
    
    # 2. محاولة الحصول على صورة
    img_path = f"{OUTPUT_DIR}/temp_image_{index}.jpg"
    images = search_pixabay_media(part, 'image')
    for image in images:
        if download_media(image, img_path, 'image'):
            enhanced_path = img_path.replace('.jpg', '_enhanced.jpg')
            enhance_image(img_path, enhanced_path)
            return {'type': 'image', 'path': enhanced_path}
    
    # 3. خلفية احترافية
    img_path = f"{OUTPUT_DIR}/background_{index}.jpg"
    color = colors[index % len(colors)]
    create_professional_background(part, color, img_path)
    return {'type': 'image', 'path': img_path}


def create_clip_professional(media, duration, text):
    """✅ إنشاء مقطع احترافي"""
    try:
        if media['type'] == 'video':
            clip = VideoFileClip(media['path'])
            
            # اختيار أفضل جزء من الفيديو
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
            clip = ImageClip(media['path']).set_duration(duration)
            clip = clip.resize((VIDEO_WIDTH, VIDEO_HEIGHT))
        
        # ✅ تأثير Ken Burns احترافي (تكبير/تصغير)
        def zoom_effect(t):
            if t < duration * 0.3:
                return 1.0 + 0.05 * (t / (duration * 0.3))
            elif t < duration * 0.7:
                return 1.05
            else:
                return 1.05 - 0.05 * ((t - duration * 0.7) / (duration * 0.3))
        
        clip = clip.resize(zoom_effect).set_position('center')
        
        # ✅ إضافة تأثيرات بصرية
        clip = clip.fx(vfx.fadein, 0.5).fx(vfx.fadeout, 0.5)
        
        return clip
        
    except Exception as e:
        print(f"⚠️ خطأ في المقطع: {e}")
        return ColorClip(size=(VIDEO_WIDTH, VIDEO_HEIGHT), color=(20, 20, 30), duration=duration)


def add_text_overlay(clip, text, duration):
    """✅ إضافة نص احترافي على الفيديو"""
    try:
        # تقسيم النص
        words = text.split()
        lines = []
        current_line = []
        for word in words:
            current_line.append(word)
            if len(' '.join(current_line)) > 10:
                lines.append(' '.join(current_line))
                current_line = []
        if current_line:
            lines.append(' '.join(current_line))
        
        display_text = '\n'.join(lines)
        
        # ✅ نص جميل مع خلفية شفافة
        txt_clip = TextClip(
            display_text,
            fontsize=55,
            color='white',
            font='Arial',
            stroke_color='black',
            stroke_width=2,
            method='caption',
            size=(VIDEO_WIDTH - 80, None)
        ).set_duration(duration)
        
        # خلفية شفافة تحت النص
        bg_clip = ColorClip(
            size=(VIDEO_WIDTH - 40, txt_clip.h + 60),
            color=(0, 0, 0),
            duration=duration
        ).set_opacity(0.5)
        
        bg_clip = bg_clip.set_position(('center', VIDEO_HEIGHT - txt_clip.h - 100))
        txt_clip = txt_clip.set_position(('center', VIDEO_HEIGHT - txt_clip.h - 80))
        
        # تأثير ظهور
        txt_clip = txt_clip.crossfadein(0.5).crossfadeout(0.5)
        bg_clip = bg_clip.crossfadein(0.5).crossfadeout(0.5)
        
        return CompositeVideoClip([clip, bg_clip, txt_clip])
        
    except Exception as e:
        print(f"⚠️ فشل إضافة النص: {e}")
        return clip


def split_story(story, n=4):
    """تقسيم القصة لـ Shorts"""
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
        print("🎬 بدء توليد YouTube Shorts احترافي")
        print("="*60)
        
        topic = pick_topic()
        print(f"📌 الموضوع: {topic}")
        
        story = generate_story(topic)
        print(f"📝 القصة: {story[:100]}...")
        
        # ✅ توليد صوت واضح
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
            print(f"⚠️ استخدام مدة افتراضية: {audio_duration} ثانية")
        
        # تقسيم القصة
        num_parts = max(3, min(5, int(audio_duration / 4)))
        parts = split_story(story, num_parts)
        print(f"📸 أجزاء: {len(parts)}")
        
        per_part = max(4, audio_duration / len(parts))
        total_duration = per_part * len(parts)
        print(f"⏱️ كل جزء: {per_part:.2f} ثانية")
        print(f"⏱️ المدة الإجمالية: {total_duration:.2f} ثانية")
        
        # الحصول على وسائط
        media_list = []
        for i, part in enumerate(parts):
            print(f"🎬 وسيط {i+1}/{len(parts)}...")
            media_list.append(get_media_for_part(part, i))
        
        # بناء الفيديو
        print("🎬 بناء الفيديو...")
        clips = []
        for i, (part, media) in enumerate(zip(parts, media_list)):
            print(f"🎬 مقطع {i+1}/{len(parts)}")
            clip = create_clip_professional(media, per_part, part)
            # ✅ إضافة نص على المقطع
            clip = add_text_overlay(clip, part, per_part)
            clips.append(clip)
        
        if not clips:
            print("❌ لا توجد مقاطع")
            return False
        
        # دمج المقاطع مع انتقالات
        from moviepy.video.compositing.transitions import crossfadein
        video = concatenate_videoclips(clips, method="compose")
        
        # إضافة الصوت
        if os.path.exists(audio_path) and os.path.getsize(audio_path) > 1024:
            try:
                audio = AudioFileClip(audio_path)
                if audio.duration > video.duration:
                    audio = audio.subclip(0, video.duration)
                elif audio.duration < video.duration:
                    # تكرار الصوت إذا كان قصيراً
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
            
            # التحقق من المدة
            try:
                check = VideoFileClip(video_path)
                actual_duration = check.duration
                print(f"⏱️ المدة الفعلية: {actual_duration:.2f} ثانية")
                if actual_duration > 60:
                    print(f"⚠️ تحذير: الفيديو أطول من 60 ثانية ({actual_duration:.2f})")
                check.close()
            except:
                pass
            
            # حفظ البيانات
            with open(f"{OUTPUT_DIR}/title.txt", "w", encoding="utf-8") as f:
                f.write(f"#shorts {topic}")
            with open(f"{OUTPUT_DIR}/description.txt", "w", encoding="utf-8") as f:
                f.write(story + "\n\n#shorts #حقائق #معلومات #شورتس")
            
            print("="*60)
            print("✅ تم إنشاء Shorts احترافي!")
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
