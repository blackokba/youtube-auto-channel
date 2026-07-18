import os
import random
import re
import requests
import asyncio
import edge_tts
from moviepy.editor import (
    ImageClip, concatenate_videoclips, 
    ColorClip, AudioFileClip
)
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from gtts import gTTS

OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
FPS = 24
TARGET_DURATION = 30  # ✅ 30 ثانية


class VideoGenerator:
    def __init__(self):
        self.pexels_api_key = os.environ.get("PEXELS_API_KEY") or os.environ.get("PEXELS_API")
        print("✅ بدء تشغيل مولد الفيديو")

    # ========== القصة (مضمونة) ==========
    def generate_story(self, topic):
        """توليد قصة طويلة كافية لـ 30 ثانية"""
        stories = {
            "حقيقة غريبة عن جسم الإنسان": "هل تعلم أن جسم الإنسان يحتوي على 206 عظام؟ لكن الأطفال يولدون بـ 300 عظمة تندمج معاً مع التقدم في العمر. قلبك ينبض حوالي 100,000 مرة في اليوم، ويضخ حوالي 7,500 لتر من الدم يومياً. أمعاؤك الدقيقة يصل طولها إلى 7 أمتار! هذه الحقائق تجعل جسم الإنسان أعجوبة حقيقية تستحق التأمل.",
            
            "حادثة غامضة لم تُحل حتى الآن": "في عام 1872، اختفت سفينة ماري سيليست في المحيط الأطلسي دون أي سبب واضح. عُثر عليها سليمة تماماً ولكن بدون أي شخص على متنها. كل ممتلكات الطاقم كانت في مكانها، والطعام كان طازجاً، ولكن لا أثر لأي من الـ 10 أشخاص الذين كانوا على متنها. هذا اللغز يظل واحداً من أعظم ألغاز البحر.",
            
            "حيوان نادر له قدرات خارقة": "الأخطبوط لديه ثلاثة قلوب ودم أزرق اللون. يمكنه تغيير لونه وشكله في ثوانٍ معدودة للتمويه. لديه 9 أدمغة، واحدة رئيسية و8 في كل ذراع! يمكنه تجديد أذرعه المفقودة، ولديه قدرة مذهلة على الهروب من أي مكان.",
            
            "اختراع غريب غيّر التاريخ": "الورق اختراع صيني قديم غيّر مسار التاريخ بالكامل. قبل الورق، كانت الكتابة على جلود الحيوانات والحجر والخشب. هذا الاختراع البسيط سمح بنشر المعرفة والعلوم في جميع أنحاء العالم. اليوم، نستخدم الورق في كل شيء من الكتب إلى التغليف.",
            
            "ظاهرة طبيعية نادرة الحدوث": "الشفق القطبي ظاهرة طبيعية مذهلة تحدث في المناطق القطبية. تنتج عن تفاعل الجسيمات المشحونة من الشمس مع الغلاف الجوي للأرض. تظهر بألوان أخضر، أزرق، وأحمر في سماء الليل. هذه الظاهرة تعتبر من أجمل مناظر الطبيعة.",
            
            "مدينة غارقة تحت الماء": "مدينة تونيس الغارقة في مصر القديمة كانت ميناءً تجارياً مهماً. غرقت تحت الماء منذ أكثر من 1000 عام بسبب الزلازل والفيضانات. اكتشف الغواصون تماثيلها ومعابدها المحفوظة تحت الماء، مما يكشف عن حضارة غنية ومتقدمة.",
            
            "قصة نجاح ملهمة غيرت العالم": "ستيف جوبز طُرد من شركته الخاصة ثم عاد ليغير العالم. قصة كفاحه تعلّمنا أن الفشل ليس نهاية الطريق. بإصراره وإبداعه، أحدث ثورة في عالم التكنولوجيا والهواتف الذكية.",
            
            "معجزة علمية غيرت فهمنا للكون": "نظرية النسبية لأينشتاين غيرت فهمنا للزمان والمكان. أثبتت أن الزمن ليس ثابتاً بل يتغير حسب السرعة والجاذبية. هذه المعجزة العلمية فتحت آفاقاً جديدة في الفيزياء وعلم الكون."
        }
        
        for key, value in stories.items():
            if key in topic or topic in key:
                return value
        
        return f"هل تعلم أن {topic}؟ هذه حقيقة مذهلة تستحق الاكتشاف. تابع الفيديو لتعرف المزيد من التفاصيل المثيرة حول هذا الموضوع الرائع. إنه عالم مليء بالأسرار والعجائب."

    # ========== الصوت (مضمون) ==========
    async def generate_audio_edge(self, text, path):
        """توليد صوت باستخدام Edge-TTS (طبيعي)"""
        try:
            print("🔊 محاولة توليد صوت طبيعي...")
            voice = "ar-SA-HamedNeural"
            communicate = edge_tts.Communicate(text, voice)
            await communicate.save(path)
            
            if os.path.exists(path) and os.path.getsize(path) > 1024:
                print("✅ تم توليد الصوت الطبيعي")
                return True
        except Exception as e:
            print(f"⚠️ فشل Edge-TTS: {e}")
        return False

    def generate_audio_gtts(self, text, path):
        """توليد صوت باستخدام gTTS (بديل مضمون)"""
        try:
            print("🔊 توليد الصوت (gTTS)...")
            tts = gTTS(text=text, lang='ar', slow=False)
            tts.save(path)
            
            if os.path.exists(path) and os.path.getsize(path) > 1024:
                print("✅ تم توليد الصوت")
                return True
        except Exception as e:
            print(f"❌ فشل gTTS: {e}")
        return False

    def generate_audio(self, text, path):
        """توليد الصوت (يحاول Edge-TTS أولاً، ثم gTTS)"""
        # محاولة Edge-TTS
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            if loop.run_until_complete(self.generate_audio_edge(text, path)):
                return True
        finally:
            loop.close()
        
        # إذا فشل، استخدم gTTS
        return self.generate_audio_gtts(text, path)

    # ========== الصور ==========
    def search_pexels(self, query):
        """البحث عن صور من Pexels"""
        if not self.pexels_api_key:
            return []
        
        try:
            url = "https://api.pexels.com/v1/search"
            headers = {"Authorization": self.pexels_api_key}
            params = {"query": query, "per_page": 5, "orientation": "portrait"}
            
            response = requests.get(url, headers=headers, params=params, timeout=20)
            if response.status_code == 200:
                data = response.json()
                return data.get("photos", [])
        except Exception as e:
            print(f"⚠️ فشل البحث: {e}")
        
        return []

    def download_image(self, url, path):
        """تحميل صورة"""
        try:
            response = requests.get(url, timeout=30)
            if response.status_code == 200:
                with open(path, 'wb') as f:
                    f.write(response.content)
                return True
        except:
            pass
        return False

    def create_background(self, text, color, output_path):
        """إنشاء خلفية ملونة مع نص"""
        img = Image.new('RGB', (VIDEO_WIDTH, VIDEO_HEIGHT), color=color)
        draw = ImageDraw.Draw(img)
        
        # دوائر زخرفية
        for _ in range(4):
            x = random.randint(100, VIDEO_WIDTH-100)
            y = random.randint(100, VIDEO_HEIGHT-100)
            r = random.randint(100, 400)
            draw.ellipse([x-r, y-r, x+r, y+r], fill=(255, 255, 255, 30))
        
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 60)
        except:
            font = ImageFont.load_default()
        
        # تقسيم النص
        words = text.split()
        lines = []
        current = []
        for w in words:
            current.append(w)
            if len(' '.join(current)) > 10:
                lines.append(' '.join(current))
                current = []
        if current:
            lines.append(' '.join(current))
        
        y_pos = (VIDEO_HEIGHT - len(lines) * 80) // 2
        for line in lines:
            try:
                bbox = draw.textbbox((0, 0), line, font=font)
                text_width = bbox[2] - bbox[0]
                x_pos = (VIDEO_WIDTH - text_width) // 2
            except:
                x_pos = 100
            
            draw.text((x_pos+3, y_pos+3), line, fill=(0, 0, 0), font=font)
            draw.text((x_pos, y_pos), line, fill=(255, 255, 255), font=font)
            y_pos += 80
        
        img.save(output_path, 'JPEG', quality=90)
        return output_path

    def generate_images(self, topic, num_images=4):
        """توليد الصور (مع صور من Pexels أو خلفيات)"""
        image_paths = []
        colors = [
            (41, 128, 185), (231, 76, 60), (46, 204, 113),
            (155, 89, 182), (241, 196, 15), (230, 126, 34),
            (52, 152, 219), (26, 188, 156)
        ]
        
        # تقسيم الموضوع إلى أجزاء
        parts = self.split_text(topic, num_images)
        
        for i in range(num_images):
            img_path = f"{OUTPUT_DIR}/img_{i}.jpg"
            success = False
            
            # محاولة تحميل صورة من Pexels
            photos = self.search_pexels(topic)
            if photos and i < len(photos):
                photo = photos[i]
                url = photo.get("src", {}).get("large")
                if url and self.download_image(url, img_path):
                    try:
                        img = Image.open(img_path)
                        img = img.resize((VIDEO_WIDTH, VIDEO_HEIGHT), Image.Resampling.LANCZOS)
                        img.save(img_path, 'JPEG', quality=85)
                        image_paths.append(img_path)
                        print(f"✅ صورة {i+1} من Pexels")
                        success = True
                    except:
                        pass
            
            # إذا فشل، استخدم خلفية ملونة
            if not success:
                print(f"🎨 خلفية ملونة {i+1}")
                color = colors[i % len(colors)]
                text = parts[i] if i < len(parts) else topic
                self.create_background(text, color, img_path)
                image_paths.append(img_path)
                print(f"✅ خلفية ملونة {i+1}")
        
        return image_paths

    def split_text(self, text, n=4):
        """تقسيم النص"""
        sentences = re.split(r'[\.\?\!]\s*', text)
        sentences = [s.strip() for s in sentences if len(s.strip()) > 5]
        
        while len(sentences) < n:
            sentences.append(sentences[0] if sentences else text)
        
        parts = []
        per = max(1, len(sentences) // n)
        for i in range(n):
            start = i * per
            end = (i + 1) * per if i < n-1 else len(sentences)
            parts.append('. '.join(sentences[start:end]) or sentences[0])
        
        return parts

    def create_clip(self, image_path, duration):
        """إنشاء مقطع فيديو"""
        try:
            img = Image.open(image_path)
            img = img.resize((VIDEO_WIDTH, VIDEO_HEIGHT), Image.Resampling.LANCZOS)
            temp = image_path.replace('.jpg', '_r.jpg')
            img.save(temp, 'JPEG', quality=85)
            return ImageClip(temp).set_duration(duration)
        except:
            return ColorClip(size=(VIDEO_WIDTH, VIDEO_HEIGHT), color=(0, 0, 0), duration=duration)

    def build_video(self, image_paths, audio_path, output_path):
        """بناء الفيديو النهائي"""
        try:
            print("🎬 بناء الفيديو...")
            
            if not image_paths:
                return False
            
            # تحميل الصوت
            audio = None
            if os.path.exists(audio_path) and os.path.getsize(audio_path) > 1024:
                try:
                    audio = AudioFileClip(audio_path)
                    total_duration = audio.duration
                    print(f"🎵 مدة الصوت: {total_duration:.2f} ثانية")
                except:
                    total_duration = TARGET_DURATION
            else:
                total_duration = TARGET_DURATION
                print("⚠️ صوت غير موجود، استخدام مدة افتراضية")
            
            # ✅ تأكد من أن المدة كافية
            if total_duration < 15:
                total_duration = 30
                print(f"⚠️ زيادة المدة إلى {total_duration} ثانية")
            
            # توزيع الوقت
            per_image = max(5, total_duration / len(image_paths))
            print(f"⏱️ كل صورة: {per_image:.2f} ثانية")
            
            # إنشاء المقاطع
            clips = []
            for i, path in enumerate(image_paths):
                print(f"🎬 مقطع {i+1}/{len(image_paths)}")
                clip = self.create_clip(path, per_image)
                clips.append(clip)
            
            if not clips:
                return False
            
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
                # التحقق من المدة
                try:
                    check = AudioFileClip(output_path)
                    duration = check.duration
                    check.close()
                    print(f"⏱️ المدة النهائية: {duration:.2f} ثانية")
                    if duration < 15:
                        print("⚠️ تحذير: الفيديو قصير جداً!")
                except:
                    pass
                
                print(f"✅ تم حفظ الفيديو: {output_path} ({size:.2f} MB)")
                return True
            
            return False
            
        except Exception as e:
            print(f"❌ خطأ في بناء الفيديو: {e}")
            return False

    def generate_video(self, topic):
        """توليد فيديو كامل"""
        try:
            print(f"🎬 بدء توليد فيديو عن: {topic}")
            
            # 1. توليد القصة (مضمونة)
            story = self.generate_story(topic)
            print(f"📝 القصة: {story[:100]}...")
            print(f"📝 طول القصة: {len(story)} حرف")
            
            # 2. توليد الصوت (Edge-TTS أو gTTS)
            audio_path = f"{OUTPUT_DIR}/voice.mp3"
            self.generate_audio(story, audio_path)
            
            # 3. توليد الصور
            image_paths = self.generate_images(topic, 4)
            print(f"🖼️ تم توليد {len(image_paths)} صورة")
            
            if not image_paths:
                return None
            
            # 4. بناء الفيديو
            video_path = f"{OUTPUT_DIR}/final_video.mp4"
            success = self.build_video(image_paths, audio_path, video_path)
            
            if success:
                return {
                    "video_path": video_path,
                    "title": f"#shorts {topic}",
                    "description": story + "\n\n#shorts #حقائق #معلومات"
                }
            
            return None
            
        except Exception as e:
            print(f"❌ خطأ في توليد الفيديو: {e}")
            return None
