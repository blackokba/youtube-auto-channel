import random
import re
import requests
import os
import time
from moviepy.editor import (
    ImageClip, concatenate_videoclips, 
    ColorClip, AudioFileClip, CompositeVideoClip,
    vfx
)
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from gtts import gTTS

OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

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
        return "حقائق مذهلة"


def get_story(topic):
    """✅ قصة جاهزة ومضمونة (بدون OpenAI)"""
    stories = {
        "حقيقة غريبة عن جسم الإنسان": "هل تعلم أن جسم الإنسان يحتوي على 206 عظام؟ لكن الأطفال يولدون بـ 300 عظمة تندمج معاً مع التقدم في العمر. كما أن قلبك ينبض حوالي 100,000 مرة في اليوم. هذه الحقائق المذهلة تجعل جسم الإنسان أعجوبة حقيقية.",
        
        "حادثة غامضة لم تُحل حتى الآن": "في عام 1872، اختفت سفينة ماري سيليست في المحيط الأطلسي دون أي سبب واضح. عُثر عليها سليمة تماماً لكن بدون أي شخص على متنها. لم يتم حل هذا اللغز حتى اليوم، ويظل واحداً من أعظم ألغاز البحر.",
        
        "حيوان نادر له قدرات خارقة": "الأخطبوط لديه ثلاثة قلوب ودم أزرق اللون. يمكنه تغيير لونه وشكله في ثوانٍ معدودة للتمويه. كما أن لديه قدرة فائقة على التجديد، حيث يمكنه إعادة نمو أذرعه المفقودة.",
        
        "اختراع غريب غيّر التاريخ": "الورق اختراع صيني قديم غيّر مسار التاريخ بالكامل. قبل الورق، كانت الكتابة على جلود الحيوانات والحجر. هذا الاختراع البسيط سمح بنشر المعرفة والعلوم في جميع أنحاء العالم.",
        
        "ظاهرة طبيعية نادرة الحدوث": "الشفق القطبي ظاهرة طبيعية مذهلة تحدث في المناطق القطبية. تنتج عن تفاعل الجسيمات المشحونة من الشمس مع الغلاف الجوي للأرض. تظهر بألوان أخضر، أزرق، وأحمر في سماء الليل.",
        
        "مدينة غارقة تحت الماء": "مدينة تونيس الغارقة في مصر القديمة كانت ميناءً تجارياً مهماً. غرقت تحت الماء منذ أكثر من 1000 عام بسبب الزلازل. اكتشفها الغواصون حديثاً مع تماثيلها ومعابدها المحفوظة تحت الماء.",
        
        "قصة نجاح ملهمة غيرت العالم": "ستيف جوبز طُرد من شركته الخاصة ثم عاد ليغير العالم. قصة كفاحه تعلّمنا أن الفشل ليس نهاية الطريق. بإصراره وإبداعه، أحدث ثورة في عالم التكنولوجيا.",
        
        "معجزة علمية غيرت فهمنا للكون": "نظرية النسبية لأينشتاين غيرت فهمنا للزمان والمكان. أثبتت أن الزمن ليس ثابتاً بل يتغير حسب السرعة والجاذبية. هذه المعجزة العلمية فتحت آفاقاً جديدة في الفيزياء."
    }
    
    # البحث عن قصة للموضوع
    for key, value in stories.items():
        if key in topic or topic in key:
            return value
    
    # قصة عامة
    return f"هل تعلم أن {topic}؟ هذه حقيقة مذهلة تستحق الاكتشاف. تابع الفيديو لتعرف المزيد من التفاصيل المثيرة حول هذا الموضوع الرائع."


def generate_audio(text, path):
    """✅ توليد صوت واضح"""
    try:
        print("🔊 توليد الصوت...")
        tts = gTTS(text=text, lang='ar', slow=False)
        tts.save(path)
        
        if os.path.exists(path) and os.path.getsize(path) > 1024:
            print(f"✅ تم توليد الصوت: {os.path.getsize(path) / 1024:.1f} KB")
            return True
    except Exception as e:
        print(f"❌ فشل توليد الصوت: {e}")
    
    return False


def download_image_from_url(url, path):
    """✅ تحميل صورة من الإنترنت"""
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(url, headers=headers, timeout=30)
        if response.status_code == 200:
            with open(path, 'wb') as f:
                f.write(response.content)
            return True
    except:
        pass
    return False


def generate_images(topic, num_images=4):
    """✅ توليد صور من الإنترنت"""
    image_paths = []
    
    # البحث عن صور من Pixabay
    search_terms = [topic, "nature", "ocean", "space", "animals", "city"]
    
    for i in range(num_images):
        img_path = f"{OUTPUT_DIR}/img_{i}.jpg"
        
        # محاولة تحميل صورة
        success = False
        
        for term in search_terms:
            try:
                print(f"🖼️ محاولة تحميل صورة {i+1} عن: {term}")
                url = f"https://picsum.photos/1080/1920?random={i+int(time.time())}"
                
                if download_image_from_url(url, img_path):
                    # تحسين الصورة
                    try:
                        img = Image.open(img_path)
                        img = img.resize((VIDEO_WIDTH, VIDEO_HEIGHT), Image.Resampling.LANCZOS)
                        img.save(img_path, 'JPEG', quality=85)
                    except:
                        pass
                    
                    image_paths.append(img_path)
                    print(f"✅ تم تحميل الصورة {i+1}")
                    success = True
                    break
            except:
                continue
        
        # إذا فشل كل شيء، استخدم خلفية ملونة
        if not success:
            print(f"🎨 إنشاء خلفية ملونة {i+1}")
            color = random.choice([
                (41, 128, 185), (231, 76, 60), (46, 204, 113),
                (155, 89, 182), (241, 196, 15), (230, 126, 34)
            ])
            img = Image.new('RGB', (VIDEO_WIDTH, VIDEO_HEIGHT), color=color)
            
            # إضافة دوائر زخرفية
            draw = ImageDraw.Draw(img)
            for _ in range(4):
                x = random.randint(100, VIDEO_WIDTH-100)
                y = random.randint(100, VIDEO_HEIGHT-100)
                r = random.randint(100, 400)
                draw.ellipse([x-r, y-r, x+r, y+r], fill=(255, 255, 255, 30))
            
            # إضافة نص
            try:
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 60)
            except:
                font = ImageFont.load_default()
            
            # نص بسيط
            lines = topic.split()
            y_pos = (VIDEO_HEIGHT - len(lines) * 80) // 2
            for line in lines:
                bbox = draw.textbbox((0, 0), line, font=font)
                text_width = bbox[2] - bbox[0]
                x_pos = (VIDEO_WIDTH - text_width) // 2
                draw.text((x_pos+2, y_pos+2), line, fill=(0, 0, 0), font=font)
                draw.text((x_pos, y_pos), line, fill=(255, 255, 255), font=font)
                y_pos += 80
            
            img.save(img_path, 'JPEG', quality=85)
            image_paths.append(img_path)
            print(f"✅ تم إنشاء خلفية ملونة {i+1}")
    
    return image_paths


def create_clip_safe(image_path, duration):
    """✅ إنشاء مقطع فيديو آمن"""
    try:
        img = Image.open(image_path)
        img = img.resize((VIDEO_WIDTH, VIDEO_HEIGHT), Image.Resampling.LANCZOS)
        temp_path = image_path.replace('.jpg', '_resized.jpg')
        img.save(temp_path, 'JPEG', quality=85)
        
        clip = ImageClip(temp_path).set_duration(duration)
        
        # تأثير تكبير بطيء
        def zoom_effect(t):
            return 1.0 + 0.03 * (t / duration)
        
        clip = clip.resize(zoom_effect).set_position('center')
        return clip
        
    except Exception as e:
        print(f"⚠️ خطأ: {e}")
        return ColorClip(size=(VIDEO_WIDTH, VIDEO_HEIGHT), color=(0, 0, 0), duration=duration)


def split_text(text, n=4):
    """✅ تقسيم النص إلى أجزاء"""
    sentences = re.split(r'[\.\?\!]\s*', text)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 5]
    
    while len(sentences) < n:
        sentences.append(sentences[0] if sentences else text)
    
    parts = []
    per_part = max(1, len(sentences) // n)
    for i in range(n):
        start = i * per_part
        end = (i + 1) * per_part if i < n-1 else len(sentences)
        part = '. '.join(sentences[start:end])
        parts.append(part if part else sentences[0])
    
    return parts


def build_video(image_paths, audio_path, output_path):
    """✅ بناء الفيديو النهائي"""
    try:
        print("🎬 بناء الفيديو...")
        
        if not image_paths:
            print("❌ لا توجد صور")
            return False
        
        # تحميل الصوت
        audio = None
        if os.path.exists(audio_path) and os.path.getsize(audio_path) > 1024:
            try:
                audio = AudioFileClip(audio_path)
                total_duration = audio.duration
                print(f"🎵 مدة الصوت: {total_duration:.2f} ثانية")
            except:
                total_duration = 30
        else:
            total_duration = 30
            print("⚠️ صوت غير موجود، استخدام مدة افتراضية")
        
        # توزيع الوقت
        per_image = max(5, total_duration / len(image_paths))
        print(f"⏱️ كل صورة: {per_image:.2f} ثانية")
        
        # إنشاء المقاطع
        clips = []
        for i, img_path in enumerate(image_paths):
            print(f"🎬 مقطع {i+1}/{len(image_paths)}")
            clip = create_clip_safe(img_path, per_image)
            clips.append(clip)
        
        if not clips:
            print("❌ لا توجد مقاطع")
            return False
        
        # دمج المقاطع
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
            
            # التحقق من المدة
            try:
                check = VideoFileClip(output_path)
                duration = check.duration
                print(f"⏱️ المدة النهائية: {duration:.2f} ثانية")
                check.close()
            except:
                pass
            
            return True
        
        return False
        
    except Exception as e:
        print(f"❌ خطأ في بناء الفيديو: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    try:
        print("="*60)
        print("🎬 بدء توليد الفيديو (نسخة مبسطة ومضمونة)")
        print("="*60)
        
        # 1. اختيار موضوع
        topic = pick_topic()
        print(f"📌 الموضوع: {topic}")
        
        # 2. الحصول على قصة (بدون OpenAI)
        story = get_story(topic)
        print(f"📝 القصة: {story[:150]}...")
        print(f"📝 طول القصة: {len(story)} حرف")
        
        # 3. توليد الصوت
        audio_path = f"{OUTPUT_DIR}/voice.mp3"
        audio_success = generate_audio(story, audio_path)
        
        # 4. توليد الصور
        image_paths = generate_images(topic, 4)
        print(f"🖼️ تم توليد {len(image_paths)} صورة")
        
        if not image_paths:
            print("❌ فشل توليد الصور")
            return
        
        # 5. بناء الفيديو
        video_path = f"{OUTPUT_DIR}/final_video.mp4"
        success = build_video(image_paths, audio_path, video_path)
        
        if success:
            # حفظ البيانات
            with open(f"{OUTPUT_DIR}/title.txt", "w", encoding="utf-8") as f:
                f.write(f"#shorts {topic}")
            with open(f"{OUTPUT_DIR}/description.txt", "w", encoding="utf-8") as f:
                f.write(story + "\n\n#shorts #حقائق #معلومات")
            
            print("="*60)
            print("✅ تم إنشاء الفيديو بنجاح!")
            print("="*60)
        else:
            print("❌ فشل إنشاء الفيديو")
            
    except Exception as e:
        print(f"❌ خطأ: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
