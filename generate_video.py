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
    vfx
)
from moviepy.audio.AudioClip import AudioClip
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import numpy as np
from gtts import gTTS

OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# إعدادات Shorts
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
FPS = 30
MAX_DURATION = 58
MIN_DURATION = 15

PIXABAY_API_KEY = "56737680-910ae18f96341e420dd4faaec"
OPENAI_API_KEY = os.environ.get("OPEN_IA_S")

# ✅ تهيئة OpenAI بالطريقة الصحيحة
if OPENAI_API_KEY:
    openai.api_key = OPENAI_API_KEY
    print("✅ OpenAI API متاحة")
else:
    print("⚠️ OpenAI API غير متاحة")


def pick_topic():
    try:
        with open("topics.txt", "r", encoding="utf-8") as f:
            topics = [line.strip() for line in f if line.strip()]
        return random.choice(topics) if topics else "حقائق مذهلة"
    except:
        return "حقائق مذهلة"


def generate_story_with_openai(topic):
    """توليد قصة باستخدام OpenAI"""
    if not OPENAI_API_KEY:
        return generate_story_fallback(topic)
    
    try:
        print("📝 توليد قصة باستخدام OpenAI...")
        
        response = openai.ChatCompletion.create(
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
    return f"""هل تعلم أن {topic}? 
    هذه حقيقة مذهلة ستغير نظرتك للعالم. 
    اكتشف المزيد من المعلومات المثيرة. 
    اشترك في القناة للمزيد من الحقائق المدهشة."""


def generate_audio_gtts(text, path):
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


async def generate_audio_async(text, path):
    return generate_audio_gtts(text, path)


def generate_images_with_openai(story_parts):
    """توليد صور باستخدام DALL-E"""
    if not OPENAI_API_KEY:
        return generate_images_fallback(story_parts)
    
    image_paths = []
    
    for i, part in enumerate(story_parts):
        try:
            print(f"🖼️ توليد صورة {i+1}...")
            
            response = openai.Image.create(
                prompt=f"{part}، منظر جميل، جودة عالية، ألوان نابضة، نسبة 9:16",
                n=1,
                size="1024x1792"
            )
            
            image_url = response.data[0].url
            img_path = f"{OUTPUT_DIR}/img_{i}.jpg"
            
            img_response = requests.get(image_url, timeout=60)
            with open(img_path, 'wb') as f:
                f.write(img_response.content)
            
            image_paths.append(img_path)
            print(f"✅ تم توليد الصورة {i+1}")
            
        except Exception as e:
            print(f"❌ فشل توليد الصورة {i+1}: {e}")
            img_path = create_fallback_image(part, i)
            image_paths.append(img_path)
    
    return image_paths if image_paths else generate_images_fallback(story_parts)


def generate_images_fallback(story_parts):
    image_paths = []
    colors = [
        (41, 128, 185), (231, 76, 60), (46, 204, 113),
        (155, 89, 182), (241, 196, 15), (230, 126, 34)
    ]
    
    for i, part in enumerate(story_parts):
        img_path = f"{OUTPUT_DIR}/fallback_img_{i}.jpg"
        color = colors[i % len(colors)]
        create_background_with_text(part, color, img_path)
        image_paths.append(img_path)
    
    return image_paths


def create_fallback_image(text, index):
    colors = [
        (41, 128, 185), (231, 76, 60), (46, 204, 113),
        (155, 89, 182), (241, 196, 15), (230, 126, 34)
    ]
    img_path = f"{OUTPUT_DIR}/fallback_{index}.jpg"
    color = colors[index % len(colors)]
    create_background_with_text(text, color, img_path)
    return img_path


def create_background_with_text(text, color, output_path):
    """إنشاء خلفية مع نص (بدون TextClip)"""
    img = Image.new('RGB', (VIDEO_WIDTH, VIDEO_HEIGHT), color=color)
    draw = ImageDraw.Draw(img)
    
    # أشكال زخرفية
    for _ in range(5):
        x = random.randint(100, VIDEO_WIDTH-100)
        y = random.randint(100, VIDEO_HEIGHT-100)
        r = random.randint(100, 400)
        draw.ellipse([x-r, y-r, x+r, y+r], fill=(255, 255, 255, 30))
    
    # إضافة نص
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
    
    y_position = (VIDEO_HEIGHT - len(lines) * 80) // 2
    for line in lines:
        try:
            bbox = draw.textbbox((0, 0), line, font=font)
            text_width = bbox[2] - bbox[0]
            x_position = (VIDEO_WIDTH - text_width) // 2
        except:
            x_position = 100
        
        # ظل
        draw.text((x_position+3, y_position+3), line, fill=(0, 0, 0), font=font)
        # نص
        draw.text((x_position, y_position), line, fill=(255, 255, 255), font=font)
        y_position += 80
    
    img.save(output_path, 'JPEG', quality=92)
    return output_path


def create_clip_safe(media, duration, text):
    """إنشاء مقطع فيديو (بدون ANTIALIAS وبدون TextClip)"""
    try:
        # استخدام Resampling.LANCZOS بدلاً من ANTIALIAS
        img = Image.open(media['path'])
        img = img.resize((VIDEO_WIDTH, VIDEO_HEIGHT), Image.Resampling.LANCZOS)
        temp_path = media['path'].replace('.jpg', '_resized.jpg')
        img.save(temp_path, 'JPEG', quality=85)
        
        clip = ImageClip(temp_path).set_duration(duration)
        
        # تأثير تكبير بسيط
        def zoom_effect(t):
            return 1.0 + 0.03 * (t / duration)
        
        clip = clip.resize(zoom_effect).set_position('center')
        clip = clip.fx(vfx.fadein, 0.3).fx(vfx.fadeout, 0.3)
        
        return clip
        
    except Exception as e:
        print(f"⚠️ خطأ في المقطع: {e}")
        return ColorClip(size=(VIDEO_WIDTH, VIDEO_HEIGHT), color=(20, 20, 30), duration=duration)


def split_story(story, n=4):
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
        print("🎬 بدء توليد فيديو Shorts")
        print("="*60)
        
        topic = pick_topic()
        print(f"📌 الموضوع: {topic}")
        
        story = generate_story_with_openai(topic)
        print(f"📝 القصة: {story[:150]}...")
        
        # توليد الصوت
        audio_path = f"{OUTPUT_DIR}/voice.mp3"
        await generate_audio_async(story, audio_path)
        
        # تقسيم القصة
        parts = split_story(story, 4)
        print(f"📸 أجزاء القصة: {len(parts)}")
        
        # توليد صور
        image_paths = generate_images_with_openai(parts)
        print(f"🖼️ تم توليد {len(image_paths)} صورة")
        
        # بناء الفيديو
        print("🎬 بناء الفيديو...")
        clips = []
        per_part = max(4, 45 / len(parts))
        
        for i, (part, img_path) in enumerate(zip(parts, image_paths)):
            print(f"🎬 مقطع {i+1}/{len(parts)}")
            media = {'type': 'image', 'path': img_path}
            clip = create_clip_safe(media, per_part, part)
            clips.append(clip)
        
        if not clips:
            print("❌ لا توجد مقاطع")
            return False
        
        final_clip = concatenate_videoclips(clips, method="compose")
        
        # إضافة الصوت
        if os.path.exists(audio_path) and os.path.getsize(audio_path) > 1024:
            try:
                audio = AudioFileClip(audio_path)
                if audio.duration > final_clip.duration:
                    audio = audio.subclip(0, final_clip.duration)
                elif audio.duration < final_clip.duration:
                    from moviepy.audio.AudioClip import concatenate_audioclips
                    repeats = int(final_clip.duration / audio.duration) + 1
                    audio = concatenate_audioclips([audio] * repeats)
                    audio = audio.subclip(0, final_clip.duration)
                final_clip = final_clip.set_audio(audio)
            except:
                pass
        
        # حفظ الفيديو
        video_path = f"{OUTPUT_DIR}/final_video.mp4"
        print("💾 حفظ الفيديو...")
        final_clip.write_videofile(
            video_path,
            fps=FPS,
            codec="libx264",
            audio_codec="aac",
            threads=2,
            preset="fast",
            verbose=False,
            logger=None
        )
        
        if os.path.exists(video_path) and os.path.getsize(video_path) > 1024:
            size = os.path.getsize(video_path) / (1024 * 1024)
            print(f"✅ تم حفظ الفيديو: {video_path} ({size:.2f} MB)")
            
            with open(f"{OUTPUT_DIR}/title.txt", "w", encoding="utf-8") as f:
                f.write(f"#shorts {topic}")
            with open(f"{OUTPUT_DIR}/description.txt", "w", encoding="utf-8") as f:
                f.write(story + "\n\n#shorts #حقائق #معلومات")
            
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
