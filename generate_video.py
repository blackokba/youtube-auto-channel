import random
import re
import requests
import edge_tts
import asyncio
from moviepy.editor import (
    AudioFileClip, ImageClip, 
    concatenate_videoclips
)
from PIL import Image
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
        f"اكتب نص قصير جداً (15-20 ثانية قراءة، حوالي 40-60 كلمة) "
        f"بالعربية الفصحى عن: {topic}. "
        f"يجب أن يكون النص مثيراً ومقسماً لـ 3 جمل قصيرة."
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
    
    fallback = f"هل تعلم أن {topic}؟ هذه حقيقة مذهلة ستغير نظرتك للعالم. اشترك في القناة للمزيد."
    return fallback


def split_script(script_text, n=3):
    """تقسيم النص إلى أجزاء"""
    sentences = re.split(r'[\.\?\!]\s*', script_text)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 5]
    
    if len(sentences) < n:
        words = script_text.split()
        chunk_size = max(1, len(words) // n)
        parts = []
        for i in range(n):
            start = i * chunk_size
            end = (i + 1) * chunk_size if i < n-1 else len(words)
            part = ' '.join(words[start:end])
            parts.append(part if part else words[0])
        return parts
    
    parts = []
    per_part = max(1, len(sentences) // n)
    for i in range(n):
        start = i * per_part
        end = (i + 1) * per_part if i < n-1 else len(sentences)
        parts.append('. '.join(sentences[start:end]))
    return parts


async def generate_audio(text, path):
    """توليد الصوت"""
    try:
        print("🔊 توليد الصوت...")
        communicate = edge_tts.Communicate(text, VOICE)
        await communicate.save(path)
        if os.path.exists(path) and os.path.getsize(path) > 0:
            print(f"✅ تم توليد الصوت: {path}")
            return True
    except Exception as e:
        print(f"❌ فشل توليد الصوت: {e}")
    return False


def generate_images(topic, script_parts):
    """توليد الصور"""
    image_paths = []
    
    for i, part in enumerate(script_parts):
        clean_part = re.sub(r'[^\w\s]', '', part)[:80]
        prompt = f"{topic}، {clean_part}، مشهد سينمائي، جودة عالية، عمودي"
        url = (
            "https://image.pollinations.ai/prompt/"
            + requests.utils.quote(prompt)
            + "?width=1080&height=1920&nologo=true"
        )
        
        img_path = f"{OUTPUT_DIR}/img_{i}.jpg"
        
        try:
            print(f"🖼️ توليد الصورة {i+1}/{len(script_parts)}...")
            r = requests.get(url, timeout=90)
            r.raise_for_status()
            
            # التحقق من الصورة
            try:
                img = Image.open(r.content)
                img.verify()
            except:
                raise ValueError("صورة غير صالحة")
            
            with open(img_path, "wb") as f:
                f.write(r.content)
            image_paths.append(img_path)
            print(f"✅ تم حفظ الصورة {i+1}")
            
        except Exception as e:
            print(f"❌ فشل توليد الصورة {i+1}: {e}")
            # صورة بديلة
            try:
                fallback_url = f"https://picsum.photos/1080/1920?random={i+int(time.time())}"
                r = requests.get(fallback_url, timeout=30)
                with open(img_path, "wb") as f:
                    f.write(r.content)
                image_paths.append(img_path)
                print(f"✅ استخدام صورة بديلة {i+1}")
            except:
                # صورة سوداء
                img = Image.new('RGB', (1080, 1920), color='black')
                img.save(img_path)
                image_paths.append(img_path)
                print(f"⚠️ استخدام صورة سوداء {i+1}")
    
    return image_paths


def build_video_simple(image_paths, audio_path, output_path):
    """بناء الفيديو بطريقة مبسطة (أكثر استقراراً)"""
    try:
        print("🎬 بدء بناء الفيديو...")
        
        # التحقق من الصور
        if not image_paths:
            print("❌ لا توجد صور")
            return False
        
        # تحميل الصوت
        if os.path.exists(audio_path) and os.path.getsize(audio_path) > 0:
            audio = AudioFileClip(audio_path)
            total_duration = audio.duration
            print(f"🎵 مدة الصوت: {total_duration:.2f} ثانية")
        else:
            print("⚠️ صوت غير موجود، استخدام مدة افتراضية")
            total_duration = 10
            audio = None
        
        # توزيع الوقت
        per_image = total_duration / len(image_paths)
        print(f"⏱️ كل صورة: {per_image:.2f} ثانية")
        
        # إنشاء مقاطع الفيديو
        clips = []
        for i, img_path in enumerate(image_paths):
            print(f"🎬 معالجة الصورة {i+1}/{len(image_paths)}")
            try:
                clip = ImageClip(img_path).set_duration(per_image)
                clip = clip.resize((VIDEO_WIDTH, VIDEO_HEIGHT))
                clips.append(clip)
            except Exception as e:
                print(f"⚠️ خطأ في الصورة {i+1}: {e}")
                # استخدام صورة سوداء
                from moviepy.editor import ColorClip
                clip = ColorClip(size=(VIDEO_WIDTH, VIDEO_HEIGHT), color=(0, 0, 0), duration=per_image)
                clips.append(clip)
        
        if not clips:
            print("❌ لا توجد مقاطع صالحة")
            return False
        
        # دمج المقاطع
        print("🔄 دمج المقاطع...")
        video = concatenate_videoclips(clips, method="compose")
        
        # إضافة الصوت
        if audio:
            video = video.set_audio(audio)
        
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
        
        # التحقق من الحفظ
        if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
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
        
        # توليد النص
        script_text = generate_script(topic)
        print(f"📝 النص: {script_text}")
        
        # توليد الصوت
        audio_path = f"{OUTPUT_DIR}/voice.mp3"
        audio_success = asyncio.run(generate_audio(script_text, audio_path))
        
        # تقسيم النص
        script_parts = split_script(script_text, 3)
        print(f"📸 أجزاء النص: {len(script_parts)}")
        for i, part in enumerate(script_parts):
            print(f"  {i+1}: {part[:40]}...")
        
        # توليد الصور
        image_paths = generate_images(topic, script_parts)
        print(f"🖼️ تم توليد {len(image_paths)} صورة")
        
        if not image_paths:
            print("❌ فشل توليد الصور")
            return
        
        # بناء الفيديو
        video_path = f"{OUTPUT_DIR}/final_video.mp4"
        success = build_video_simple(image_paths, audio_path, video_path)
        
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
