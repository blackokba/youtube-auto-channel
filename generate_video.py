import random
import re
import requests
import edge_tts
import asyncio
from moviepy.editor import (
    AudioFileClip, ImageClip, 
    concatenate_videoclips, ColorClip
)
from PIL import Image, ImageFilter
import os
import time
import json
from datetime import datetime

# إعدادات
VOICE = "ar-SA-HamedNeural"
OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# إعدادات الفيديو
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
FPS = 24


def pick_topic():
    """اختيار موضوع عشوائي"""
    try:
        with open("topics.txt", "r", encoding="utf-8") as f:
            topics = [line.strip() for line in f if line.strip()]
        return random.choice(topics) if topics else "حقائق مذهلة"
    except:
        return "حقائق مذهلة عن العالم"


def generate_script(topic, max_retries=3):
    """توليد النص"""
    prompt = (
        f"اكتب نص قصير جداً (10-15 ثانية قراءة، حوالي 30-40 كلمة) "
        f"بالعربية الفصحى عن: {topic}. "
        f"اجعل النص بسيطاً ومثيراً."
    )
    url = "https://text.pollinations.ai/" + requests.utils.quote(prompt)
    
    for attempt in range(max_retries):
        try:
            print(f"🔄 محاولة توليد النص {attempt+1}/{max_retries}")
            r = requests.get(url, timeout=60)
            r.raise_for_status()
            script = r.text.strip()
            script = re.sub(r'[^\w\s،\.\?\!]', '', script)
            if len(script) > 20:
                print(f"✅ تم توليد النص: {script[:50]}...")
                return script
        except Exception as e:
            print(f"❌ فشل توليد النص: {e}")
            time.sleep(2)
    
    # نص قصير جداً للاختبار
    return f"هل تعلم أن {topic}؟ هذه حقيقة مذهلة."


def split_script(script_text, n=3):
    """تقسيم النص إلى أجزاء"""
    # تقسيم حسب الجمل
    sentences = re.split(r'[\.\?\!]\s*', script_text)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 3]
    
    if len(sentences) < n:
        # إذا كان النص قصيراً، كرر الجمل
        while len(sentences) < n:
            sentences.append(sentences[0] if sentences else script_text)
    
    # توزيع الجمل
    parts = []
    per_part = max(1, len(sentences) // n)
    for i in range(n):
        start = i * per_part
        end = (i + 1) * per_part if i < n-1 else len(sentences)
        part = '. '.join(sentences[start:end])
        parts.append(part if part else sentences[0])
    
    return parts


async def generate_audio(text, path, max_retries=3):
    """توليد الصوت مع إعادة المحاولة"""
    for attempt in range(max_retries):
        try:
            print(f"🔊 محاولة توليد الصوت {attempt+1}/{max_retries}")
            communicate = edge_tts.Communicate(text, VOICE)
            await communicate.save(path)
            if os.path.exists(path) and os.path.getsize(path) > 0:
                print(f"✅ تم توليد الصوت: {path}")
                return True
        except Exception as e:
            print(f"❌ فشل توليد الصوت (محاولة {attempt+1}): {e}")
            await asyncio.sleep(3)
    
    # إذا فشل الصوت، استخدم صوت افتراضي
    print("⚠️ فشل توليد الصوت، استخدام صوت بديل...")
    return await generate_fallback_audio(text, path)


async def generate_fallback_audio(text, path):
    """توليد صوت بديل باستخدام gTTS"""
    try:
        from gtts import gTTS
        tts = gTTS(text=text, lang='ar')
        tts.save(path)
        if os.path.exists(path) and os.path.getsize(path) > 0:
            print(f"✅ تم توليد صوت بديل: {path}")
            return True
    except Exception as e:
        print(f"❌ فشل الصوت البديل: {e}")
    
    # إنشاء صوت صامت
    try:
        from moviepy.audio.AudioClip import AudioClip
        import numpy as np
        
        duration = 10
        def make_frame(t):
            return np.zeros((2,))
        audio = AudioClip(make_frame, duration=duration)
        audio.write_audiofile(path, fps=44100, verbose=False, logger=None)
        print(f"✅ تم إنشاء صوت صامت")
        return True
    except:
        return False


def generate_images_simple(topic, script_parts):
    """توليد الصور بطريقة مبسطة"""
    image_paths = []
    
    for i, part in enumerate(script_parts):
        img_path = f"{OUTPUT_DIR}/img_{i}.jpg"
        
        # محاولة 1: استخدام Pollinations
        try:
            print(f"🖼️ توليد الصورة {i+1}/{len(script_parts)}...")
            clean_part = re.sub(r'[^\w\s]', '', part)[:60]
            prompt = f"{topic}، {clean_part}، منظر طبيعي، جودة عالية"
            url = (
                "https://image.pollinations.ai/prompt/"
                + requests.utils.quote(prompt)
                + "?width=1080&height=1920&nologo=true"
            )
            r = requests.get(url, timeout=60)
            r.raise_for_status()
            
            # التحقق من الصورة
            try:
                img = Image.open(r.content)
                img.verify()
                # إعادة فتح للحفظ
                img = Image.open(r.content)
                img.save(img_path, 'JPEG', quality=85)
                image_paths.append(img_path)
                print(f"✅ تم حفظ الصورة {i+1}")
                continue
            except:
                pass
        except Exception as e:
            print(f"⚠️ فشل Pollinations: {e}")
        
        # محاولة 2: صورة عشوائية من Picsum
        try:
            print(f"📸 استخدام صورة عشوائية {i+1}...")
            url = f"https://picsum.photos/1080/1920?random={i+int(time.time())}"
            r = requests.get(url, timeout=30)
            img = Image.open(r.content)
            img.save(img_path, 'JPEG', quality=85)
            image_paths.append(img_path)
            print(f"✅ تم حفظ صورة عشوائية {i+1}")
            continue
        except:
            pass
        
        # محاولة 3: صورة خلفية ملونة
        try:
            print(f"🎨 إنشاء خلفية ملونة {i+1}...")
            colors = [(255, 100, 100), (100, 200, 255), (255, 200, 100)]
            color = colors[i % len(colors)]
            img = Image.new('RGB', (1080, 1920), color=color)
            img.save(img_path, 'JPEG', quality=85)
            image_paths.append(img_path)
            print(f"✅ تم إنشاء خلفية ملونة {i+1}")
        except Exception as e:
            print(f"❌ فشل كل شيء للصورة {i+1}: {e}")
    
    return image_paths


def create_clip_safe(image_path, duration):
    """إنشاء مقطع فيديو بأمان"""
    try:
        # فتح الصورة
        img = Image.open(image_path)
        # تغيير الحجم دون استخدام ANTIALIAS (مهم!)
        img = img.resize((VIDEO_WIDTH, VIDEO_HEIGHT), Image.Resampling.LANCZOS)
        img_path_temp = image_path.replace('.jpg', '_resized.jpg')
        img.save(img_path_temp, 'JPEG', quality=85)
        
        # إنشاء المقطع
        clip = ImageClip(img_path_temp).set_duration(duration)
        return clip
    except Exception as e:
        print(f"⚠️ خطأ في إنشاء المقطع: {e}")
        # مقطع أسود بديل
        return ColorClip(size=(VIDEO_WIDTH, VIDEO_HEIGHT), color=(0, 0, 0), duration=duration)


def build_video_safe(image_paths, audio_path, output_path):
    """بناء الفيديو بطريقة آمنة"""
    try:
        print("🎬 بدء بناء الفيديو...")
        
        # التحقق من الصور
        if not image_paths:
            print("❌ لا توجد صور")
            return False
        
        # تحميل الصوت
        audio = None
        if os.path.exists(audio_path) and os.path.getsize(audio_path) > 0:
            try:
                audio = AudioFileClip(audio_path)
                total_duration = min(audio.duration, 30)  # حد أقصى 30 ثانية
                print(f"🎵 مدة الصوت: {total_duration:.2f} ثانية")
            except:
                audio = None
        
        if not audio:
            print("⚠️ صوت غير موجود، استخدام مدة افتراضية")
            total_duration = 9  # 9 ثواني كحد أدنى
        
        # توزيع الوقت
        per_image = max(3, total_duration / len(image_paths))  # كل صورة 3 ثواني على الأقل
        print(f"⏱️ كل صورة: {per_image:.2f} ثانية")
        
        # إنشاء المقاطع
        clips = []
        for i, img_path in enumerate(image_paths):
            print(f"🎬 معالجة الصورة {i+1}/{len(image_paths)}")
            clip = create_clip_safe(img_path, per_image)
            clips.append(clip)
        
        # دمج المقاطع
        print("🔄 دمج المقاطع...")
        video = concatenate_videoclips(clips, method="compose")
        
        # إضافة الصوت
        if audio:
            # قص الصوت ليتناسب مع الفيديو
            if audio.duration > video.duration:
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
        
        # التحقق
        if os.path.exists(output_path) and os.path.getsize(output_path) > 1024:
            size = os.path.getsize(output_path) / (1024 * 1024)
            print(f"✅ تم حفظ الفيديو: {output_path} ({size:.2f} MB)")
            return True
        else:
            print("❌ فشل حفظ الفيديو")
            return False
            
    except Exception as e:
        print(f"❌ خطأ في بناء الفيديو: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    try:
        print("="*50)
        print("🚀 بدء توليد الفيديو")
        print("="*50)
        
        # اختيار موضوع
        topic = pick_topic()
        print(f"📌 الموضوع: {topic}")
        
        # توليد النص القصير
        script_text = generate_script(topic)
        print(f"📝 النص: {script_text}")
        
        # توليد الصوت
        audio_path = f"{OUTPUT_DIR}/voice.mp3"
        audio_success = asyncio.run(generate_audio(script_text, audio_path))
        
        # تقسيم النص
        script_parts = split_script(script_text, 3)
        print(f"📸 أجزاء النص: {len(script_parts)}")
        
        # توليد الصور
        image_paths = generate_images_simple(topic, script_parts)
        print(f"🖼️ تم توليد {len(image_paths)} صورة")
        
        if not image_paths:
            print("❌ فشل توليد الصور")
            return
        
        # بناء الفيديو
        video_path = f"{OUTPUT_DIR}/final_video.mp4"
        success = build_video_safe(image_paths, audio_path, video_path)
        
        if success:
            print(f"✅ تم إنشاء الفيديو: {video_path}")
            
            # حفظ البيانات
            with open(f"{OUTPUT_DIR}/title.txt", "w", encoding="utf-8") as f:
                f.write(f"#shorts {topic}")
            with open(f"{OUTPUT_DIR}/description.txt", "w", encoding="utf-8") as f:
                f.write(script_text + "\n\n#shorts #حقائق #معلومات")
            
            print("="*50)
            print("✅ اكتمل توليد الفيديو بنجاح!")
            print("="*50)
        else:
            print("❌ فشل إنشاء الفيديو")
            
    except Exception as e:
        print(f"❌ خطأ: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
