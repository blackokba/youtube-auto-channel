import random
import re
import requests
import edge_tts
import asyncio
from moviepy.editor import (
    AudioFileClip, ImageClip, CompositeVideoClip,
    concatenate_videoclips, ColorClip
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
FPS = 30


def pick_topic():
    """اختيار موضوع عشوائي من ملف topics.txt مع تتبع الموضوعات المستخدمة"""
    log_file = f"{OUTPUT_DIR}/used_topics.json"
    
    # قراءة الموضوعات المستخدمة
    used_topics = []
    if os.path.exists(log_file):
        try:
            with open(log_file, "r", encoding="utf-8") as f:
                used_topics = json.load(f)
        except:
            used_topics = []
    
    # قراءة جميع الموضوعات
    try:
        with open("topics.txt", "r", encoding="utf-8") as f:
            topics = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print("⚠️ ملف topics.txt غير موجود، استخدام موضوع افتراضي")
        return "حقائق مذهلة عن العالم"
    
    if not topics:
        return "حقائق مذهلة عن العالم"
    
    # اختيار موضوع غير مستخدم
    available = [t for t in topics if t not in used_topics]
    if not available:
        used_topics = []  # إعادة تعيين إذا انتهت الموضوعات
        available = topics
    
    chosen = random.choice(available)
    used_topics.append(chosen)
    
    # حفظ الموضوعات المستخدمة (الاحتفاظ بآخر 50)
    if len(used_topics) > 50:
        used_topics = used_topics[-50:]
    
    with open(log_file, "w", encoding="utf-8") as f:
        json.dump(used_topics, f, ensure_ascii=False)
    
    return chosen


def generate_script(topic, max_retries=3):
    """توليد النص مع إعادة المحاولة"""
    prompt = (
        f"اكتب نص قصير جداً (25-30 ثانية قراءة، حوالي 60-80 كلمة) "
        f"بالعربية الفصحى المبسطة عن: {topic}. "
        f"يجب أن يبدأ بجملة مثيرة تجذب الانتباه خلال أول 3 ثوانٍ، "
        f"ويكون مقسماً لـ 3 فقرات قصيرة (جملة أو جملتين لكل فقرة). "
        f"يجب أن تكون الجمل كاملة المعنى ومنظمة. "
        f"لا تكتب أرقاماً أو عناوين، فقط النص المتصل."
    )
    url = "https://text.pollinations.ai/" + requests.utils.quote(prompt)
    
    for attempt in range(max_retries):
        try:
            print(f"🔄 محاولة توليد النص {attempt+1}/{max_retries}")
            r = requests.get(url, timeout=60)
            r.raise_for_status()
            script = r.text.strip()
            # تنظيف النص
            script = re.sub(r'[^\w\s،\.\?\!]', '', script)
            if len(script) > 20:
                print(f"✅ تم توليد النص: {script[:50]}...")
                return script
        except Exception as e:
            print(f"❌ فشل توليد النص (محاولة {attempt+1}): {e}")
            time.sleep(2)
    
    # نص افتراضي
    fallback = f"هل تعلم أن {topic}؟ هذه حقيقة مذهلة ستغير نظرتك للعالم. اكتشف المزيد من المعلومات المثيرة في هذا الفيديو القصير. اشترك في القناة للمزيد من الحقائق المدهشة."
    print(f"⚠️ استخدام نص افتراضي: {fallback[:50]}...")
    return fallback


def split_script_into_parts(script_text, n=3):
    """تقسيم النص إلى أجزاء منطقية حسب الجمل"""
    # تقسيم النص إلى جمل
    sentences = re.split(r'[\.\?\!]\s*', script_text)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 5]
    
    if len(sentences) < n:
        # إذا كان عدد الجمل أقل من المطلوب
        words = script_text.split()
        chunk_size = max(1, len(words) // n)
        parts = []
        for i in range(n):
            start = i * chunk_size
            end = (i + 1) * chunk_size if i < n-1 else len(words)
            part = ' '.join(words[start:end])
            if part:
                parts.append(part)
            else:
                parts.append(words[0] if words else "معلومة مذهلة")
        return parts
    
    # توزيع الجمل على الأجزاء
    parts = []
    sentences_per_part = max(1, len(sentences) // n)
    for i in range(n):
        start = i * sentences_per_part
        end = (i + 1) * sentences_per_part if i < n-1 else len(sentences)
        part = '. '.join(sentences[start:end])
        if part:
            parts.append(part)
        else:
            parts.append(sentences[0] if sentences else "معلومة مذهلة")
    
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
            await asyncio.sleep(2)
    return False


def generate_images(topic, script_parts, max_retries=3):
    """توليد الصور مع إعادة المحاولة"""
    image_paths = []
    
    for i, part in enumerate(script_parts):
        # تحسين الـ prompt لكل صورة
        clean_part = re.sub(r'[^\w\s]', '', part)[:100]
        prompt = f"{topic}، {clean_part}، مشهد سينمائي، جودة عالية، عمودي، أسلوب واقعي، إضاءة درامية"
        url = (
            "https://image.pollinations.ai/prompt/"
            + requests.utils.quote(prompt)
            + "?width=1080&height=1920&nologo=true"
        )
        
        img_path = f"{OUTPUT_DIR}/img_{i}.jpg"
        success = False
        
        for attempt in range(max_retries):
            try:
                print(f"🖼️ محاولة توليد الصورة {i+1}/{len(script_parts)} (محاولة {attempt+1}/{max_retries})")
                r = requests.get(url, timeout=90)
                r.raise_for_status()
                
                # التحقق من أن الملف صورة صالحة
                try:
                    img = Image.open(r.content)
                    img.verify()
                    # إعادة فتح الصورة للتأكد
                    img = Image.open(r.content)
                    if img.size[0] < 100 or img.size[1] < 100:
                        raise ValueError("الصورة صغيرة جداً")
                except Exception as img_error:
                    print(f"⚠️ خطأ في التحقق من الصورة: {img_error}")
                    raise
                
                with open(img_path, "wb") as f:
                    f.write(r.content)
                image_paths.append(img_path)
                success = True
                print(f"✅ تم حفظ الصورة {i+1}: {img_path}")
                break
            except Exception as e:
                print(f"❌ فشل توليد الصورة {i+1} (محاولة {attempt+1}): {e}")
                time.sleep(3)
        
        if not success:
            # صورة بديلة في حال الفشل
            print(f"⚠️ استخدام صورة بديلة للصورة {i+1}")
            fallback_url = f"https://picsum.photos/1080/1920?random={i+int(time.time())}"
            try:
                r = requests.get(fallback_url, timeout=30)
                with open(img_path, "wb") as f:
                    f.write(r.content)
                image_paths.append(img_path)
                print(f"✅ تم حفظ الصورة البديلة {i+1}")
            except Exception as e:
                print(f"❌ فشل حتى في الصورة البديلة: {e}")
                # صورة سوداء كحل أخير
                img = Image.new('RGB', (1080, 1920), color='black')
                img.save(img_path)
                image_paths.append(img_path)
    
    return image_paths


def create_ken_burns_effect(image_path, duration):
    """إنشاء تأثير Ken Burns مع تكبير بطيء"""
    try:
        # التحقق من وجود الصورة
        if not os.path.exists(image_path):
            print(f"⚠️ الصورة غير موجودة: {image_path}")
            return ColorClip(size=(VIDEO_WIDTH, VIDEO_HEIGHT), color=(0, 0, 0), duration=duration)
        
        try:
            img = Image.open(image_path)
            width, height = img.size
        except Exception as e:
            print(f"⚠️ خطأ في فتح الصورة: {e}")
            return ColorClip(size=(VIDEO_WIDTH, VIDEO_HEIGHT), color=(0, 0, 0), duration=duration)
        
        clip = ImageClip(image_path).set_duration(duration)
        
        # تكبير تدريجي
        def resize_func(t):
            scale = 1.0 + 0.06 * (t / duration)
            return scale
        
        clip = clip.resize(resize_func)
        clip = clip.set_position('center')
        
        return clip
    except Exception as e:
        print(f"❌ خطأ في تطبيق Ken Burns: {e}")
        return ColorClip(size=(VIDEO_WIDTH, VIDEO_HEIGHT), color=(0, 0, 0), duration=duration)


def build_video(image_paths, audio_path, output_path):
    """بناء الفيديو النهائي"""
    try:
        # التحقق من وجود الصوت
        if not os.path.exists(audio_path):
            print(f"⚠️ ملف الصوت غير موجود: {audio_path}")
            # إنشاء صوت وهمي
            from moviepy.audio.AudioClip import AudioClip
            import numpy as np
            
            duration = 15  # مدة افتراضية
            # إنشاء صوت صامت
            def make_frame(t):
                return np.zeros((2,))
            audio = AudioClip(make_frame, duration=duration)
            audio_path_tmp = f"{OUTPUT_DIR}/temp_audio.mp3"
            audio.write_audiofile(audio_path_tmp, fps=44100)
            audio = AudioFileClip(audio_path_tmp)
        else:
            audio = AudioFileClip(audio_path)
        
        total_duration = audio.duration
        print(f"🎵 مدة الصوت: {total_duration:.2f} ثانية")
        
        # توزيع الوقت على الصور
        per_image = total_duration / len(image_paths)
        print(f"⏱️ كل صورة: {per_image:.2f} ثانية")
        
        # إنشاء مقاطع الفيديو مع تأثير Ken Burns
        clips = []
        for i, p in enumerate(image_paths):
            print(f"🎬 معالجة الصورة {i+1}/{len(image_paths)}")
            clip = create_ken_burns_effect(p, per_image)
            clips.append(clip)
        
        # دمج المقاطع
        print("🔄 دمج مقاطع الفيديو...")
        video = concatenate_videoclips(clips, method="compose")
        video = video.set_audio(audio)
        
        # التأكد من الحجم الصحيح
        video = video.resize((VIDEO_WIDTH, VIDEO_HEIGHT))
        
        # حفظ الفيديو
        print("💾 حفظ الفيديو...")
        video.write_videofile(
            output_path,
            fps=FPS,
            codec="libx264",
            audio_codec="aac",
            threads=4,
            preset="medium",
            verbose=False,
            logger=None
        )
        
        print(f"✅ تم حفظ الفيديو: {output_path}")
        return True
    except Exception as e:
        print(f"❌ خطأ في بناء الفيديو: {e}")
        import traceback
        traceback.print_exc()
        return False


def log_run(status, topic, error=None):
    """تسجيل حالة التشغيل"""
    log_file = f"{OUTPUT_DIR}/run_log.json"
    logs = []
    if os.path.exists(log_file):
        try:
            with open(log_file, "r", encoding="utf-8") as f:
                logs = json.load(f)
        except:
            logs = []
    
    logs.append({
        "timestamp": datetime.now().isoformat(),
        "topic": topic,
        "status": status,
        "error": str(error) if error else None
    })
    
    # الاحتفاظ بآخر 100 تشغيل فقط
    if len(logs) > 100:
        logs = logs[-100:]
    
    with open(log_file, "w", encoding="utf-8") as f:
        json.dump(logs, f, ensure_ascii=False, indent=2)


def main():
    try:
        print("🚀 بدء توليد الفيديو...")
        start_time = time.time()
        
        # اختيار موضوع
        topic = pick_topic()
        print(f"📌 الموضوع المختار: {topic}")
        
        # توليد النص
        script_text = generate_script(topic)
        print(f"📝 النص: {script_text[:100]}...")
        
        # توليد الصوت
        audio_path = f"{OUTPUT_DIR}/voice.mp3"
        success = asyncio.run(generate_audio(script_text, audio_path))
        if not success:
            print("⚠️ فشل توليد الصوت")
            # نستمر مع فيديو بدون صوت
        else:
            print("✅ تم توليد الصوت بنجاح")
        
        # تقسيم النص لأجزاء الصور
        script_parts = split_script_into_parts(script_text, 3)
        print(f"📸 أجزاء النص: {len(script_parts)} أجزاء")
        for i, part in enumerate(script_parts):
            print(f"  الجزء {i+1}: {part[:50]}...")
        
        # توليد الصور
        image_paths = generate_images(topic, script_parts)
        print(f"🖼️ تم توليد {len(image_paths)} صورة")
        
        if not image_paths:
            print("❌ فشل توليد الصور")
            log_run("failed", topic, "فشل توليد الصور")
            return
        
        # بناء الفيديو
        video_path = f"{OUTPUT_DIR}/final_video.mp4"
        success = build_video(image_paths, audio_path, video_path)
        if success:
            print(f"✅ تم إنشاء الفيديو: {video_path}")
            
            # حفظ البيانات للرفع
            with open(f"{OUTPUT_DIR}/title.txt", "w", encoding="utf-8") as f:
                f.write(f"#shorts {topic}")
            with open(f"{OUTPUT_DIR}/description.txt", "w", encoding="utf-8") as f:
                desc = script_text + "\n\n#shorts #حقائق #معلومات #ثقافة #تعليم #shortsarab"
                f.write(desc)
            
            elapsed = time.time() - start_time
            print(f"⏱️ الوقت المستغرق: {elapsed:.2f} ثانية")
            log_run("success", topic)
        else:
            print("❌ فشل إنشاء الفيديو")
            log_run("failed", topic, "فشل إنشاء الفيديو")
            
    except Exception as e:
        print(f"❌ خطأ عام: {e}")
        import traceback
        traceback.print_exc()
        log_run("failed", "unknown", str(e))


if __name__ == "__main__":
    main()
