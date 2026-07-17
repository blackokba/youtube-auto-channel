import random
import re
import requests
import os
import time
from moviepy.editor import (
    ImageClip, concatenate_videoclips, 
    ColorClip, AudioFileClip, CompositeVideoClip
)
from PIL import Image, ImageDraw, ImageFont
import numpy as np

OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
FPS = 24
MIN_DURATION = 20


def pick_topic():
    """اختيار موضوع عشوائي"""
    try:
        with open("topics.txt", "r", encoding="utf-8") as f:
            topics = [line.strip() for line in f if line.strip()]
        return random.choice(topics) if topics else "حقائق مذهلة"
    except:
        return "حقائق مذهلة عن العالم"


def generate_script(topic):
    """توليد نص طويل"""
    try:
        prompt = f"اكتب 8 جمل مفيدة بالعربية عن: {topic}. اجعل النص مشوقاً ومفيداً."
        url = "https://text.pollinations.ai/" + requests.utils.quote(prompt)
        r = requests.get(url, timeout=30)
        script = r.text.strip()
        if len(script) > 100:
            return script
    except:
        pass
    
    # نص افتراضي مضمون
    return f"""هل تعلم أن {topic}؟ 
    هذه حقيقة مذهلة ستغير نظرتك للعالم. 
    هناك العديد من الأسرار المخفية حول هذا الموضوع. 
    اكتشف معنا المزيد من المعلومات المثيرة. 
    تابع الفيديو حتى النهاية لتعرف كل التفاصيل. 
    اشترك في القناة للمزيد من الحقائق المدهشة. 
    شارك هذا الفيديو مع أصدقائك لتعم الفائدة. 
    لا تنسى الضغط على زر الإعجاب إذا أعجبك المحتوى."""


def generate_audio_silent(duration):
    """إنشاء صوت صامت بمدة محددة"""
    try:
        from moviepy.audio.AudioClip import AudioClip
        # صوت صامت
        def make_frame(t):
            return np.zeros((2,))
        audio = AudioClip(make_frame, duration=duration)
        path = f"{OUTPUT_DIR}/silent_audio.mp3"
        audio.write_audiofile(path, fps=44100, verbose=False, logger=None)
        return path
    except:
        return None


def create_image_with_text(text, color, output_path):
    """إنشاء صورة مع نص (بدون اعتماد على خطوط خارجية)"""
    img = Image.new('RGB', (VIDEO_WIDTH, VIDEO_HEIGHT), color=color)
    draw = ImageDraw.Draw(img)
    
    # إضافة أشكال عشوائية
    for _ in range(5):
        x = random.randint(50, VIDEO_WIDTH-50)
        y = random.randint(50, VIDEO_HEIGHT-50)
        r = random.randint(50, 300)
        colors_light = [
            (255, 255, 255, 50),
            (255, 255, 200, 40),
            (200, 255, 255, 40)
        ]
        draw.ellipse([x-r, y-r, x+r, y+r], fill=random.choice(colors_light))
    
    # إضافة مستطيلات زخرفية
    for _ in range(3):
        x1 = random.randint(0, VIDEO_WIDTH-200)
        y1 = random.randint(0, VIDEO_HEIGHT-100)
        x2 = x1 + random.randint(100, 300)
        y2 = y1 + random.randint(50, 150)
        draw.rectangle([x1, y1, x2, y2], outline=(255, 255, 255, 80), width=3)
    
    # محاولة إضافة نص (بدون خطوط خارجية)
    try:
        # استخدام الخط الافتراضي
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
        
        # رسم النص
        y_position = VIDEO_HEIGHT // 2 - (len(lines) * 30)
        for line in lines:
            # ظل النص
            bbox = draw.textbbox((0, 0), line, font=font)
            text_width = bbox[2] - bbox[0]
            x_position = (VIDEO_WIDTH - text_width) // 2
            draw.text((x_position+2, y_position+2), line, fill=(0, 0, 0), font=font)
            draw.text((x_position, y_position), line, fill=(255, 255, 255), font=font)
            y_position += 40
    except:
        pass
    
    img.save(output_path, 'JPEG', quality=85)
    return output_path


def generate_images_with_text(script_parts):
    """توليد صور مع نص"""
    image_paths = []
    colors = [
        (41, 128, 185), (231, 76, 60), (46, 204, 113),
        (155, 89, 182), (241, 196, 15), (230, 126, 34),
        (52, 152, 219), (26, 188, 156), (142, 68, 173)
    ]
    
    for i, part in enumerate(script_parts):
        img_path = f"{OUTPUT_DIR}/img_{i}.jpg"
        color = colors[i % len(colors)]
        
        # محاولة تحميل صورة من الإنترنت
        try:
            print(f"🖼️ محاولة تحميل صورة {i+1}...")
            prompt = f"{part[:50]} منظر جميل"
            url = "https://image.pollinations.ai/prompt/" + requests.utils.quote(prompt) + "?width=1080&height=1920&nologo=true"
            r = requests.get(url, timeout=20)
            if r.status_code == 200:
                img = Image.open(r.content)
                img.save(img_path, 'JPEG', quality=80)
                image_paths.append(img_path)
                print(f"✅ صورة {i+1} من الإنترنت")
                continue
        except:
            pass
        
        # استخدام خلفية ملونة مع نص
        print(f"🎨 إنشاء خلفية ملونة مع نص {i+1}...")
        create_image_with_text(part[:100], color, img_path)
        image_paths.append(img_path)
        print(f"✅ تم إنشاء صورة {i+1}")
    
    return image_paths


def create_clip_safe(image_path, duration):
    """إنشاء مقطع فيديو بأمان"""
    try:
        # فتح الصورة
        img = Image.open(image_path)
        
        # تغيير الحجم (بدون ANTIALIAS)
        img = img.resize((VIDEO_WIDTH, VIDEO_HEIGHT), Image.Resampling.LANCZOS)
        temp_path = image_path.replace('.jpg', '_resized.jpg')
        img.save(temp_path, 'JPEG', quality=85)
        
        # إنشاء المقطع
        clip = ImageClip(temp_path).set_duration(duration)
        
        # تأثير تكبير بسيط
        def resize_func(t):
            scale = 1.0 + 0.04 * (t / duration)
            return scale
        
        clip = clip.resize(resize_func)
        clip = clip.set_position('center')
        return clip
    except Exception as e:
        print(f"⚠️ خطأ في الصورة: {e}")
        return ColorClip(size=(VIDEO_WIDTH, VIDEO_HEIGHT), color=(50, 50, 50), duration=duration)


def build_video_complete(image_paths, audio_path, output_path):
    """بناء الفيديو الكامل"""
    try:
        print("🎬 بدء بناء الفيديو...")
        
        if not image_paths:
            print("❌ لا توجد صور")
            return False
        
        # تحميل الصوت أو إنشاء صوت صامت
        audio = None
        audio_duration = MIN_DURATION
        
        if os.path.exists(audio_path) and os.path.getsize(audio_path) > 1000:
            try:
                audio = AudioFileClip(audio_path)
                audio_duration = max(MIN_DURATION, audio.duration)
                print(f"🎵 مدة الصوت: {audio_duration:.2f} ثانية")
            except:
                pass
        
        # إنشاء صوت صامت إذا لم يوجد
        if not audio:
            print("🔇 استخدام صوت صامت")
            silent_path = generate_audio_silent(audio_duration)
            if silent_path:
                audio = AudioFileClip(silent_path)
        
        # توزيع الوقت
        per_image = max(6, audio_duration / len(image_paths))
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
            if audio.duration > video.duration:
                audio = audio.subclip(0, video.duration)
            elif audio.duration < video.duration:
                # تكرار الصوت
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


def main():
    try:
        print("="*60)
        print("🚀 بدء توليد الفيديو الكامل")
        print("="*60)
        
        # 1. اختيار موضوع
        topic = pick_topic()
        print(f"📌 الموضوع: {topic}")
        
        # 2. توليد النص
        script_text = generate_script(topic)
        print(f"📝 النص: {script_text[:100]}...")
        
        # 3. تقسيم النص لأجزاء
        parts = re.split(r'[\.\?\!]\s*', script_text)
        parts = [p.strip() for p in parts if len(p.strip()) > 10]
        while len(parts) < 3:
            parts.append(parts[0] if parts else script_text)
        parts = parts[:3]
        print(f"📸 أجزاء النص: {len(parts)}")
        
        # 4. توليد الصور (بدون صوت)
        image_paths = generate_images_with_text(parts)
        print(f"🖼️ تم توليد {len(image_paths)} صورة")
        
        if not image_paths:
            print("❌ فشل توليد الصور")
            return
        
        # 5. بناء الفيديو (بدون صوت خارجي)
        video_path = f"{OUTPUT_DIR}/final_video.mp4"
        success = build_video_complete(image_paths, None, video_path)
        
        if success:
            print(f"✅ تم إنشاء الفيديو: {video_path}")
            
            # حفظ البيانات للرفع
            with open(f"{OUTPUT_DIR}/title.txt", "w", encoding="utf-8") as f:
                f.write(f"#shorts {topic}")
            with open(f"{OUTPUT_DIR}/description.txt", "w", encoding="utf-8") as f:
                f.write(script_text + "\n\n#shorts #حقائق #معلومات #ثقافة #تعليم")
            
            print("="*60)
            print("✅ اكتمل توليد الفيديو بنجاح!")
            print("="*60)
        else:
            print("❌ فشل إنشاء الفيديو")
            
    except Exception as e:
        print(f"❌ خطأ عام: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
