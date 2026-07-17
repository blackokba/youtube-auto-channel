import random
import re
import requests
import asyncio
import edge_tts
import os
import time
import json
from datetime import datetime
from moviepy.editor import (
    AudioFileClip, ImageClip, 
    concatenate_videoclips, ColorClip,
    CompositeVideoClip, TextClip
)
from PIL import Image, ImageDraw, ImageFont
import pyttsx3

# إعدادات
OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
FPS = 24
MIN_DURATION = 15  # أقل مدة للفيديو (15 ثانية)
MAX_DURATION = 30  # أقصى مدة للفيديو (30 ثانية)


def pick_topic():
    """اختيار موضوع عشوائي"""
    try:
        with open("topics.txt", "r", encoding="utf-8") as f:
            topics = [line.strip() for line in f if line.strip()]
        return random.choice(topics) if topics else "حقائق مذهلة"
    except:
        return "حقائق مذهلة عن العالم"


def generate_script(topic, max_retries=3):
    """توليد نص طويل بما يكفي (30-40 ثانية)"""
    prompt = (
        f"اكتب نص بالعربية الفصحى عن: {topic}. "
        f"يجب أن يكون النص طويلاً بحيث يستغرق قراءته 25-30 ثانية. "
        f"اكتب 5-6 جمل مفيدة ومثيرة عن الموضوع."
    )
    url = "https://text.pollinations.ai/" + requests.utils.quote(prompt)
    
    for attempt in range(max_retries):
        try:
            print(f"🔄 محاولة توليد النص {attempt+1}/{max_retries}")
            r = requests.get(url, timeout=60)
            r.raise_for_status()
            script = r.text.strip()
            script = re.sub(r'[^\w\s،\.\?\!]', '', script)
            # تأكد من أن النص طويل بما يكفي
            if len(script) > 100:
                print(f"✅ تم توليد النص ({len(script)} حرف)")
                return script
        except Exception as e:
            print(f"❌ فشل توليد النص: {e}")
            time.sleep(2)
    
    # نص افتراضي طويل
    return f"""هل تعلم أن {topic}؟ هذه حقيقة مذهلة ستغير نظرتك للعالم. 
    هناك العديد من الأسرار المخفية حول هذا الموضوع. 
    اكتشف معنا المزيد من المعلومات المثيرة في هذا الفيديو القصير. 
    اشترك في القناة للمزيد من الحقائق المدهشة. 
    شارك هذا الفيديو مع أصدقائك لتعم الفائدة."""


def split_script(script_text, n=3):
    """تقسيم النص إلى أجزاء متساوية"""
    words = script_text.split()
    chunk_size = max(1, len(words) // n)
    parts = []
    for i in range(n):
        start = i * chunk_size
        end = (i + 1) * chunk_size if i < n-1 else len(words)
        part = ' '.join(words[start:end])
        parts.append(part if part else words[0])
    return parts


async def generate_audio_edge_tts(text, path, max_retries=3):
    """توليد الصوت باستخدام Edge TTS"""
    voice = "ar-SA-HamedNeural"
    
    for attempt in range(max_retries):
        try:
            print(f"🔊 محاولة توليد الصوت (Edge TTS) {attempt+1}/{max_retries}")
            communicate = edge_tts.Communicate(text, voice)
            await communicate.save(path)
            if os.path.exists(path) and os.path.getsize(path) > 1024:
                print(f"✅ تم توليد الصوت: {os.path.getsize(path)} بايت")
                return True
        except Exception as e:
            print(f"❌ فشل Edge TTS: {e}")
            await asyncio.sleep(2)
    
    return False


def generate_audio_pyttsx3(text, path):
    """توليد الصوت باستخدام pyttsx3 (بديل)"""
    try:
        print("🔊 محاولة توليد الصوت (pyttsx3)...")
        engine = pyttsx3.init()
        
        # إعدادات الصوت العربية
        voices = engine.getProperty('voices')
        for voice in voices:
            if 'arabic' in voice.name.lower() or 'ar' in voice.id.lower():
                engine.setProperty('voice', voice.id)
                break
        
        engine.setProperty('rate', 130)  # سرعة القراءة
        engine.setProperty('volume', 1.0)
        
        # حفظ الصوت كملف
        engine.save_to_file(text, path)
        engine.runAndWait()
        
        if os.path.exists(path) and os.path.getsize(path) > 1024:
            print(f"✅ تم توليد الصوت (pyttsx3): {os.path.getsize(path)} بايت")
            return True
    except Exception as e:
        print(f"❌ فشل pyttsx3: {e}")
    
    return False


async def generate_audio(text, path):
    """توليد الصوت باستخدام أي طريقة متاحة"""
    # المحاولة الأولى: Edge TTS
    success = await generate_audio_edge_tts(text, path)
    if success:
        return True
    
    # المحاولة الثانية: pyttsx3
    success = generate_audio_pyttsx3(text, path)
    if success:
        return True
    
    # المحاولة الثالثة: صوت افتراضي (طويل بما يكفي)
    print("⚠️ جميع محاولات الصوت فشلت، استخدام صوت افتراضي")
    return create_dummy_audio(text, path)


def create_dummy_audio(text, path):
    """إنشاء صوت افتراضي طويل بما يكفي"""
    try:
        from moviepy.audio.AudioClip import AudioClip
        import numpy as np
        
        # تقدير مدة الصوت (حسب طول النص)
        words = text.split()
        estimated_duration = max(15, len(words) * 0.3)  # 0.3 ثانية لكل كلمة
        print(f"⏱️ مدة الصوت المقدرة: {estimated_duration} ثانية")
        
        # إنشاء صوت صامت مع نبضات بسيطة
        def make_frame(t):
            # موجات جيبية بسيطة لإعطاء إحساس بالصوت
            if t < estimated_duration:
                frequency = 440 + 100 * (t / estimated_duration)
                value = 0.3 * np.sin(2 * np.pi * frequency * t)
                return np.array([value, value])
            return np.zeros((2,))
        
        audio = AudioClip(make_frame, duration=estimated_duration)
        audio.write_audiofile(path, fps=44100, verbose=False, logger=None)
        
        if os.path.exists(path) and os.path.getsize(path) > 1024:
            print(f"✅ تم إنشاء صوت افتراضي: {estimated_duration} ثانية")
            return True
    except Exception as e:
        print(f"❌ فشل إنشاء صوت افتراضي: {e}")
    
    return False


def generate_images(topic, script_parts):
    """توليد صور متنوعة"""
    image_paths = []
    
    for i, part in enumerate(script_parts):
        img_path = f"{OUTPUT_DIR}/img_{i}.jpg"
        
        # محاولة تحميل صورة
        try:
            print(f"🖼️ محاولة توليد صورة {i+1}/{len(script_parts)}...")
            clean_part = re.sub(r'[^\w\s]', '', part)[:80]
            prompt = f"{topic}، {clean_part}، مشهد سينمائي، جودة عالية، عمودي"
            url = "https://image.pollinations.ai/prompt/" + requests.utils.quote(prompt) + "?width=1080&height=1920&nologo=true"
            r = requests.get(url, timeout=60)
            if r.status_code == 200:
                img = Image.open(r.content)
                img.save(img_path, 'JPEG', quality=85)
                image_paths.append(img_path)
                print(f"✅ تم حفظ الصورة {i+1}")
                continue
        except:
            pass
        
        # استخدام خلفية ملونة مع رسم بسيط
        try:
            print(f"🎨 إنشاء خلفية ملونة {i+1}...")
            colors = [
                (41, 128, 185), (231, 76, 60), (46, 204, 113),
                (155, 89, 182), (241, 196, 15), (230, 126, 34)
            ]
            color = colors[i % len(colors)]
            img = Image.new('RGB', (VIDEO_WIDTH, VIDEO_HEIGHT), color=color)
            
            # إضافة بعض الأشكال البسيطة
            draw = ImageDraw.Draw(img)
            for _ in range(5):
                x = random.randint(0, VIDEO_WIDTH)
                y = random.randint(0, VIDEO_HEIGHT)
                r = random.randint(50, 200)
                draw.ellipse([x-r, y-r, x+r, y+r], fill=(255, 255, 255, 50))
            
            img.save(img_path, 'JPEG', quality=85)
            image_paths.append(img_path)
            print(f"✅ تم إنشاء خلفية {i+1}")
        except Exception as e:
            print(f"❌ فشل إنشاء صورة {i+1}: {e}")
    
    return image_paths


def create_clip_safe(image_path, duration):
    """إنشاء مقطع فيديو بأمان"""
    try:
        img = Image.open(image_path)
        img = img.resize((VIDEO_WIDTH, VIDEO_HEIGHT), Image.Resampling.LANCZOS)
        temp_path = image_path.replace('.jpg', '_resized.jpg')
        img.save(temp_path, 'JPEG', quality=85)
        
        clip = ImageClip(temp_path).set_duration(duration)
        
        # تأثير تكبير بسيط (Ken Burns)
        def resize_func(t):
            scale = 1.0 + 0.03 * (t / duration)
            return scale
        
        clip = clip.resize(resize_func)
        clip = clip.set_position('center')
        return clip
    except Exception as e:
        print(f"⚠️ خطأ في إنشاء المقطع: {e}")
        return ColorClip(size=(VIDEO_WIDTH, VIDEO_HEIGHT), color=(0, 0, 0), duration=duration)


def build_video(image_paths, audio_path, output_path):
    """بناء الفيديو النهائي مع الصوت"""
    try:
        print("🎬 بدء بناء الفيديو...")
        
        if not image_paths:
            print("❌ لا توجد صور")
            return False
        
        # تحميل الصوت
        audio = None
        audio_duration = MIN_DURATION  # مدة افتراضية
        
        if os.path.exists(audio_path) and os.path.getsize(audio_path) > 1024:
            try:
                audio = AudioFileClip(audio_path)
                audio_duration = audio.duration
                print(f"🎵 مدة الصوت: {audio_duration:.2f} ثانية")
            except Exception as e:
                print(f"⚠️ خطأ في تحميل الصوت: {e}")
        
        # تأكد من أن المدة كافية
        if audio_duration < MIN_DURATION:
            audio_duration = MIN_DURATION
            print(f"⚠️ زيادة المدة إلى {MIN_DURATION} ثانية")
        
        # توزيع الوقت
        per_image = max(4, audio_duration / len(image_paths))
        total_duration = per_image * len(image_paths)
        print(f"⏱️ كل صورة: {per_image:.2f} ثانية")
        print(f"⏱️ المدة الإجمالية: {total_duration:.2f} ثانية")
        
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
            # قص أو تمديد الصوت ليتناسب مع الفيديو
            if audio.duration > video.duration:
                audio = audio.subclip(0, video.duration)
            elif audio.duration < video.duration:
                # تكرار الصوت إذا كان قصيراً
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
            preset="medium",
            verbose=False,
            logger=None
        )
        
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


async def main_async():
    """الوظيفة الرئيسية غير المتزامنة"""
    try:
        print("="*60)
        print("🚀 بدء توليد الفيديو الكامل")
        print("="*60)
        
        # اختيار موضوع
        topic = pick_topic()
        print(f"📌 الموضوع: {topic}")
        
        # توليد النص
        script_text = generate_script(topic)
        print(f"📝 النص: {script_text[:100]}...")
        print(f"📝 طول النص: {len(script_text)} حرف")
        
        # توليد الصوت
        audio_path = f"{OUTPUT_DIR}/voice.mp3"
        audio_success = await generate_audio(script_text, audio_path)
        print(f"🔊 حالة الصوت: {'✅ نجاح' if audio_success else '❌ فشل'}")
        
        # تقسيم النص
        script_parts = split_script(script_text, 3)
        print(f"📸 أجزاء النص: {len(script_parts)}")
        
        # توليد الصور
        image_paths = generate_images(topic, script_parts)
        print(f"🖼️ تم توليد {len(image_paths)} صورة")
        
        if not image_paths:
            print("❌ فشل توليد الصور")
            return False
        
        # بناء الفيديو
        video_path = f"{OUTPUT_DIR}/final_video.mp4"
        success = build_video(image_paths, audio_path, video_path)
        
        if success:
            print(f"✅ تم إنشاء الفيديو: {video_path}")
            
            # حفظ البيانات
            with open(f"{OUTPUT_DIR}/title.txt", "w", encoding="utf-8") as f:
                f.write(f"#shorts {topic}")
            with open(f"{OUTPUT_DIR}/description.txt", "w", encoding="utf-8") as f:
                f.write(script_text + "\n\n#shorts #حقائق #معلومات #ثقافة #تعليم")
            
            print("="*60)
            print("✅ اكتمل توليد الفيديو بنجاح!")
            print("="*60)
            return True
        else:
            print("❌ فشل إنشاء الفيديو")
            return False
            
    except Exception as e:
        print(f"❌ خطأ: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """تشغيل الوظيفة الرئيسية"""
    success = asyncio.run(main_async())
    return success


if __name__ == "__main__":
    main()
