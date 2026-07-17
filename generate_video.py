import random
import re
import requests
import os
import time
import json
import asyncio
import openai
from moviepy.editor import (
    VideoFileClip, ImageClip, concatenate_videoclips, 
    ColorClip, AudioFileClip, CompositeVideoClip,
    vfx, TextClip
)
from moviepy.audio.AudioClip import AudioClip
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import numpy as np
from gtts import gTTS

# ✅ قراءة مفتاح OpenAI من المتغيرات البيئية
OPENAI_API_KEY = os.environ.get("OPEN_IA_S")
if OPENAI_API_KEY:
    openai.api_key = OPENAI_API_KEY
    print("✅ OpenAI API متاحة")
else:
    print("⚠️ OpenAI API غير متاحة")

OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# إعدادات Shorts
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
FPS = 30
MAX_DURATION = 58
MIN_DURATION = 15

PIXABAY_API_KEY = "56737680-910ae18f96341e420dd4faaec"


def pick_topic():
    try:
        with open("topics.txt", "r", encoding="utf-8") as f:
            topics = [line.strip() for line in f if line.strip()]
        return random.choice(topics) if topics else "حقائق مذهلة"
    except:
        return "حقائق مذهلة"


def generate_story_with_openai(topic):
    """✅ توليد قصة باستخدام OpenAI (جودة عالية)"""
    if not OPENAI_API_KEY:
        return generate_story_fallback(topic)
    
    try:
        print("📝 توليد قصة باستخدام OpenAI...")
        
        response = openai.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "أنت كاتب قصص محترف. اكتب قصة قصيرة مشوقة بالعربية."},
                {"role": "user", "content": f"اكتب قصة قصيرة جداً (5-6 جمل) بالعربية عن: {topic}. اجعل القصة مثيرة ومفيدة."}
            ],
            max_tokens=200,
            temperature=0.7
        )
        
        story = response.choices[0].message.content.strip()
        print(f"✅ تم توليد القصة: {story[:100]}...")
        return story
        
    except Exception as e:
        print(f"❌ فشل OpenAI: {e}")
        return generate_story_fallback(topic)


def generate_story_fallback(topic):
    """قصة احتياطية في حال فشل OpenAI"""
    return f"""هل تعلم أن {topic}? 
    هذه حقيقة مذهلة ستغير نظرتك للعالم. 
    اكتشف المزيد من المعلومات المثيرة. 
    اشترك في القناة للمزيد من الحقائق المدهشة."""


def generate_images_with_openai(story_parts):
    """✅ توليد صور باستخدام OpenAI DALL-E"""
    if not OPENAI_API_KEY:
        return generate_images_fallback(story_parts)
    
    image_paths = []
    
    for i, part in enumerate(story_parts):
        try:
            print(f"🖼️ توليد صورة {i+1} باستخدام DALL-E...")
            
            response = openai.images.generate(
                model="dall-e-3",
                prompt=f"{part}، أسلوب كرتوني، جودة عالية، ألوان نابضة بالحياة، نسبة 9:16",
                size="1024x1792",
                quality="standard",
                n=1
            )
            
            # تحميل الصورة
            image_url = response.data[0].url
            img_path = f"{OUTPUT_DIR}/openai_img_{i}.jpg"
            
            img_response = requests.get(image_url, timeout=60)
            with open(img_path, 'wb') as f:
                f.write(img_response.content)
            
            # تحسين الصورة
            enhance_image(img_path, img_path)
            image_paths.append(img_path)
            print(f"✅ تم توليد الصورة {i+1}")
            
        except Exception as e:
            print(f"❌ فشل توليد الصورة {i+1}: {e}")
            # استخدام صورة بديلة
            img_path = create_fallback_image(part, i)
            image_paths.append(img_path)
    
    return image_paths if image_paths else generate_images_fallback(story_parts)


def generate_images_fallback(story_parts):
    """صور احتياطية في حال فشل DALL-E"""
    image_paths = []
    colors = [
        (41, 128, 185), (231, 76, 60), (46, 204, 113),
        (155, 89, 182), (241, 196, 15), (230, 126, 34)
    ]
    
    for i, part in enumerate(story_parts):
        img_path = f"{OUTPUT_DIR}/fallback_img_{i}.jpg"
        color = colors[i % len(colors)]
        create_professional_background(part, color, img_path)
        image_paths.append(img_path)
    
    return image_paths


def create_fallback_image(text, index):
    """إنشاء خلفية احترافية"""
    colors = [
        (41, 128, 185), (231, 76, 60), (46, 204, 113),
        (155, 89, 182), (241, 196, 15), (230, 126, 34)
    ]
    img_path = f"{OUTPUT_DIR}/fallback_{index}.jpg"
    color = colors[index % len(colors)]
    create_professional_background(text, color, img_path)
    return img_path


def enhance_image(image_path, output_path):
    """تحسين جودة الصورة"""
    try:
        img = Image.open(image_path)
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(1.2)
        img = img.filter(ImageFilter.SHARPEN)
        img = img.resize((VIDEO_WIDTH, VIDEO_HEIGHT), Image.Resampling.LANCZOS)
        img.save(output_path, 'JPEG', quality=92)
        return output_path
    except:
        return image_path


def create_professional_background(text, color, output_path):
    """إنشاء خلفية احترافية مع نص"""
    img = Image.new('RGB', (VIDEO_WIDTH, VIDEO_HEIGHT), color=color)
    draw = ImageDraw.Draw(img)
    
    # أشكال هندسية
    shapes = [
        (100, 100, 400, 400, (255, 255, 255, 20)),
        (600, 300, 900, 700, (255, 255, 255, 15)),
        (200, 1200, 600, 1600, (255, 255, 255, 25)),
        (700, 1400, 1000, 1800, (255, 255, 255, 10))
    ]
    
    for x1, y1, x2, y2, fill_color in shapes:
        draw.ellipse([x1, y1, x2, y2], fill=fill_color)
    
    # إضافة نص
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 70)
    except:
        font = ImageFont.load_default()
    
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
    
    y_position = (VIDEO_HEIGHT - len(lines) * 80) // 2
    for line in lines:
        try:
            bbox = draw.textbbox((0, 0), line, font=font)
            text_width = bbox[2] - bbox[0]
            x_position = (VIDEO_WIDTH - text_width) // 2
        except:
            x_position = 100
        
        for offset in [(3, 3), (2, 2), (1, 1)]:
            draw.text((x_position + offset[0], y_position + offset[1]), 
                     line, fill=(0, 0, 0, 128), font=font)
        draw.text((x_position, y_position), line, fill=(255, 255, 255), font=font)
        y_position += 80
    
    img.save(output_path, 'JPEG', quality=92)
    return output_path


async def generate_audio_async(text, path):
    """توليد الصوت"""
    try:
        print("🔊 توليد الصوت...")
        tts = gTTS(text=text, lang='ar', slow=False)
        tts.save(path)
        
        if os.path.exists(path) and os.path.getsize(path) > 1024:
            print("✅ تم توليد الصوت")
            return True
    except Exception as e:
        print(f"❌ فشل توليد الصوت: {e}")
    
    return False


def split_story(story, n=4):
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


def create_clip_professional(media, duration, text):
    """إنشاء مقطع احترافي"""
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
            
        else:
            clip = ImageClip(media['path']).set_duration(duration)
            clip = clip.resize((VIDEO_WIDTH, VIDEO_HEIGHT))
        
        # تأثير Ken Burns
        def zoom_effect(t):
            if t < duration * 0.3:
                return 1.0 + 0.05 * (t / (duration * 0.3))
            elif t < duration * 0.7:
                return 1.05
            else:
                return 1.05 - 0.05 * ((t - duration * 0.7) / (duration * 0.3))
        
        clip = clip.resize(zoom_effect).set_position('center')
        clip = clip.fx(vfx.fadein, 0.5).fx(vfx.fadeout, 0.5)
        
        return clip
        
    except Exception as e:
        print(f"⚠️ خطأ في المقطع: {e}")
        return ColorClip(size=(VIDEO_WIDTH, VIDEO_HEIGHT), color=(20, 20, 30), duration=duration)


def add_text_overlay(clip, text, duration):
    """إضافة نص على الفيديو"""
    try:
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
        
        bg_clip = ColorClip(
            size=(VIDEO_WIDTH - 40, txt_clip.h + 60),
            color=(0, 0, 0),
            duration=duration
        ).set_opacity(0.5)
        
        bg_clip = bg_clip.set_position(('center', VIDEO_HEIGHT - txt_clip.h - 100))
        txt_clip = txt_clip.set_position(('center', VIDEO_HEIGHT - txt_clip.h - 80))
        
        txt_clip = txt_clip.crossfadein(0.5).crossfadeout(0.5)
        bg_clip = bg_clip.crossfadein(0.5).crossfadeout(0.5)
        
        return CompositeVideoClip([clip, bg_clip, txt_clip])
        
    except Exception as e:
        print(f"⚠️ فشل إضافة النص: {e}")
        return clip


async def main_async():
    try:
        print("="*60)
        print("🎬 بدء توليد فيديو Shorts باستخدام OpenAI")
        print("="*60)
        
        # 1. اختيار موضوع
        topic = pick_topic()
        print(f"📌 الموضوع: {topic}")
        
        # 2. توليد قصة باستخدام OpenAI
        story = generate_story_with_openai(topic)
        print(f"📝 القصة: {story[:150]}...")
        
        # 3. توليد الصوت
        audio_path = f"{OUTPUT_DIR}/voice.mp3"
        await generate_audio_async(story, audio_path)
        
        # 4. تقسيم القصة
        parts = split_story(story, 4)
        print(f"📸 أجزاء القصة: {len(parts)}")
        
        # 5. توليد الصور باستخدام OpenAI
        image_paths = generate_images_with_openai(parts)
        print(f"🖼️ تم توليد {len(image_paths)} صورة")
        
        # 6. إنشاء المقاطع
        print("🎬 بناء الفيديو...")
        clips = []
        for i, (part, img_path) in enumerate(zip(parts, image_paths)):
            print(f"🎬 مقطع {i+1}/{len(parts)}")
            media = {'type': 'image', 'path': img_path}
            per_part = max(4, len(parts) / 4)
            clip = create_clip_professional(media, per_part, part)
            clip = add_text_overlay(clip, part, per_part)
            clips.append(clip)
        
        if not clips:
            print("❌ لا توجد مقاطع")
            return False
        
        # 7. دمج المقاطع
        video = concatenate_videoclips(clips, method="compose")
        
        # 8. إضافة الصوت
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
        
        # 9. حفظ الفيديو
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
            
            # حفظ البيانات
            with open(f"{OUTPUT_DIR}/title.txt", "w", encoding="utf-8") as f:
                f.write(f"#shorts {topic}")
            with open(f"{OUTPUT_DIR}/description.txt", "w", encoding="utf-8") as f:
                f.write(story + "\n\n#shorts #حقائق #معلومات #شورتس")
            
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
