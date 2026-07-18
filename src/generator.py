import os
import random
import re
import requests
import asyncio
import edge_tts
import tempfile
from moviepy.editor import (
    VideoFileClip, ImageClip, concatenate_videoclips, 
    ColorClip, AudioFileClip, CompositeVideoClip, 
    vfx, TextClip, concatenate_audioclips
)
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import numpy as np
import google.generativeai as genai

OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
FPS = 24

# قائمة الأصوات العربية الطبيعية من Edge-TTS
ARABIC_VOICES = {
    "saudi_man": "ar-SA-HamedNeural",
    "egyptian_man": "ar-EG-SalmaNeural", 
    "female": "ar-SA-ZariyahNeural",
    "emirati": "ar-AE-FatimaNeural",
    "moroccan": "ar-MA-MounaNeural"
}


class CreativeVideoGenerator:
    def __init__(self):
        self.gemini_api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GIMINI_API")
        self.pexels_api_key = os.environ.get("PEXELS_API_KEY") or os.environ.get("PEXELS_API")
        
        # اختيار صوت عشوائي لكل فيديو (لمسة إبداعية)
        self.voice_name = random.choice(list(ARABIC_VOICES.keys()))
        self.voice_id = ARABIC_VOICES[self.voice_name]
        print(f"🎙️ الصوت المختار: {self.voice_name} ({self.voice_id})")
        
        if self.gemini_api_key:
            genai.configure(api_key=self.gemini_api_key)
            self.model = genai.GenerativeModel("gemini-2.0-flash-exp")
            print("✅ Gemini API متاحة")
        else:
            self.model = None
            print("⚠️ Gemini API غير متاحة")

    # ========== القصة (Gemini أو افتراضية) ==========
    def generate_story(self, topic):
        """توليد قصة إبداعية باستخدام Gemini"""
        if self.model:
            try:
                prompt = f"""اكتب قصة قصيرة جداً (5-6 جمل) بالعربية عن: {topic}.
                اجعل القصة مثيرة، وكأنها تُروى على مشاهد متحركة.
                استخدم لغة بسيطة وجذابة، مع تنويع في الإيقاع."""
                response = self.model.generate_content(prompt)
                story = response.text.strip()
                if len(story) > 50:
                    return story
            except Exception as e:
                print(f"❌ فشل Gemini: {e}")
        
        # قصة افتراضية إبداعية
        return f"""في عالم مليء بالأسرار، يقف {topic} كأحد أعظم الألغاز.
        كل يوم، نكتشف زاوية جديدة من هذه الحقيقة المذهلة.
        إنها تدعونا للتأمل والدهشة، وتذكرنا بأن الكون لا يزال يحمل الكثير.
        تابع معنا لاكتشاف المزيد من العجائب في هذا الفيديو القصير."""

    # ========== الصوت الطبيعي (Edge-TTS) ==========
    async def generate_audio_edge_tts(self, text, path):
        """توليد صوت بشري طبيعي باستخدام Edge-TTS"""
        try:
            print(f"🔊 توليد صوت طبيعي بـ {self.voice_name}...")
            communicate = edge_tts.Communicate(text, self.voice_id)
            await communicate.save(path)
            
            if os.path.exists(path) and os.path.getsize(path) > 1024:
                # تحسين الصوت: إزالة الصمت من البداية والنهاية
                from moviepy.audio.io.AudioFileClip import AudioFileClip
                audio = AudioFileClip(path)
                
                # تقليل الضوضاء (تأثير بسيط)
                from moviepy.audio.fx.all import audio_fadein, audio_fadeout
                audio = audio_fadein(audio, 0.3)
                audio = audio_fadeout(audio, 0.3)
                
                audio.write_audiofile(path, fps=44100, verbose=False, logger=None)
                print(f"✅ تم توليد صوت {self.voice_name}")
                return True
        except Exception as e:
            print(f"❌ فشل Edge-TTS: {e}")
        return False

    def generate_audio(self, text, path):
        """توليد الصوت بشكل متزامن"""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(self.generate_audio_edge_tts(text, path))
        finally:
            loop.close()

    # ========== البحث المزدوج عن الفيديوهات (إبداعي) ==========
    def search_pexels_dual(self, query, num_videos=2):
        """البحث عن فيديوهين مختلفين لكل مشهد (نظام مزدوج)"""
        if not self.pexels_api_key:
            return []
        
        # كلمات مفتاحية إضافية للإبداع
        creative_terms = ["cinematic", "aesthetic", "moody", "atmospheric", "beautiful"]
        selected_term = random.choice(creative_terms)
        enhanced_query = f"{query} {selected_term} cinematic"
        
        try:
            url = "https://api.pexels.com/videos/search"
            headers = {"Authorization": self.pexels_api_key}
            params = {"query": enhanced_query, "per_page": 10, "orientation": "portrait"}
            
            response = requests.get(url, headers=headers, params=params, timeout=20)
            if response.status_code == 200:
                data = response.json()
                videos = data.get("videos", [])
                
                # ترشيح الفيديوهات التي تحتوي على جودة عالية
                filtered = []
                for video in videos:
                    video_files = video.get("video_files", [])
                    for vf in video_files:
                        if vf.get("quality") in ["hd", "4k"] and vf.get("width", 0) >= 720:
                            filtered.append(video)
                            break
                
                # اختيار فيديوهين مختلفين
                if len(filtered) >= 2:
                    selected = random.sample(filtered, 2)
                    return selected
                elif filtered:
                    # إذا كان هناك فيديو واحد فقط، أعده مرتين (سيتكرر)
                    return filtered + filtered
        except Exception as e:
            print(f"⚠️ فشل البحث المزدوج: {e}")
        
        # إذا فشل كل شيء، ارجع قائمة فارغة (سيتم استخدام الخلفيات)
        return []

    def download_video(self, video_data, output_path):
        """تحميل فيديو من Pexels"""
        try:
            video_files = video_data.get("video_files", [])
            # اختيار أفضل جودة متاحة
            video_url = None
            for quality in ["hd", "4k", "medium", "small"]:
                for vf in video_files:
                    if vf.get("quality") == quality:
                        video_url = vf.get("link")
                        if video_url:
                            break
                if video_url:
                    break
            
            if not video_url:
                return False
            
            response = requests.get(video_url, stream=True, timeout=60)
            if response.status_code == 200:
                with open(output_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                return True
        except Exception as e:
            print(f"⚠️ فشل تحميل الفيديو: {e}")
        return False

    # ========== إنشاء خلفيات إبداعية ==========
    def create_cinematic_background(self, text, color, output_path, style="cinematic"):
        """إنشاء خلفية سينمائية مع تأثيرات إبداعية"""
        img = Image.new('RGB', (VIDEO_WIDTH, VIDEO_HEIGHT), color=color)
        draw = ImageDraw.Draw(img)
        
        # تأثيرات إبداعية
        # 1. تدرج لوني
        for i in range(VIDEO_HEIGHT):
            ratio = i / VIDEO_HEIGHT
            r = int(color[0] * (1 - ratio * 0.3))
            g = int(color[1] * (1 - ratio * 0.3))
            b = int(color[2] * (1 - ratio * 0.3))
            draw.rectangle([(0, i), (VIDEO_WIDTH, i+1)], fill=(r, g, b))
        
        # 2. أشكال إبداعية
        for _ in range(5):
            x = random.randint(100, VIDEO_WIDTH-100)
            y = random.randint(100, VIDEO_HEIGHT-100)
            r = random.randint(100, 400)
            # شفافية عشوائية
            alpha = random.randint(20, 60)
            draw.ellipse([x-r, y-r, x+r, y+r], fill=(255, 255, 255, alpha))
        
        # 3. خطوط عشوائية (لمسة سينمائية)
        for _ in range(3):
            x1 = random.randint(0, VIDEO_WIDTH)
            y1 = random.randint(0, VIDEO_HEIGHT)
            x2 = random.randint(0, VIDEO_WIDTH)
            y2 = random.randint(0, VIDEO_HEIGHT)
            draw.line([(x1, y1), (x2, y2)], fill=(255, 255, 255, 30), width=2)
        
        # 4. نص إبداعي
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 60)
        except:
            font = ImageFont.load_default()
        
        words = text.split()
        lines = []
        current = []
        for w in words:
            current.append(w)
            if len(' '.join(current)) > 12:
                lines.append(' '.join(current))
                current = []
        if current:
            lines.append(' '.join(current))
        
        # وضع النص في منتصف الفيديو مع ظل جميل
        y_pos = (VIDEO_HEIGHT - len(lines) * 80) // 2
        for line in lines:
            try:
                bbox = draw.textbbox((0, 0), line, font=font)
                text_width = bbox[2] - bbox[0]
                x_pos = (VIDEO_WIDTH - text_width) // 2
            except:
                x_pos = 100
            
            # ظل متعدد
            for offset in [(4, 4), (3, 3), (2, 2), (1, 1)]:
                draw.text((x_pos + offset[0], y_pos + offset[1]), 
                         line, fill=(0, 0, 0, 128), font=font)
            draw.text((x_pos, y_pos), line, fill=(255, 255, 255), font=font)
            y_pos += 80
        
        img.save(output_path, 'JPEG', quality=92)
        return output_path

    # ========== توليد المشاهد الإبداعية ==========
    def generate_creative_scene(self, topic, index, duration):
        """توليد مشهد إبداعي واحد (فيديو أو خلفية)"""
        scene_path = f"{OUTPUT_DIR}/scene_{index}.mp4"
        
        # 1. محاولة الحصول على فيديوهين من Pexels (نظام مزدوج)
        videos = self.search_pexels_dual(topic, 2)
        
        if len(videos) >= 2:
            # تحميل الفيديو الأول
            video1_path = f"{OUTPUT_DIR}/temp_video_{index}_1.mp4"
            video2_path = f"{OUTPUT_DIR}/temp_video_{index}_2.mp4"
            
            if (self.download_video(videos[0], video1_path) and 
                self.download_video(videos[1], video2_path)):
                
                try:
                    # تحميل كلا الفيديوهين
                    clip1 = VideoFileClip(video1_path)
                    clip2 = VideoFileClip(video2_path)
                    
                    # تقليل المدة
                    if clip1.duration > duration:
                        clip1 = clip1.subclip(random.uniform(0, max(0, clip1.duration - duration)), duration)
                    if clip2.duration > duration:
                        clip2 = clip2.subclip(random.uniform(0, max(0, clip2.duration - duration)), duration)
                    
                    # تغيير الحجم
                    clip1 = clip1.resize((VIDEO_WIDTH, VIDEO_HEIGHT))
                    clip2 = clip2.resize((VIDEO_WIDTH, VIDEO_HEIGHT))
                    
                    # تأثير انتقال إبداعي بين الفيديوهين (تقسيم الشاشة)
                    from moviepy.video.fx.all import crop
                    half_width = VIDEO_WIDTH // 2
                    
                    clip1_left = crop(clip1, x1=0, y1=0, x2=half_width, y2=VIDEO_HEIGHT)
                    clip2_right = crop(clip2, x1=half_width, y1=0, x2=VIDEO_WIDTH, y2=VIDEO_HEIGHT)
                    
                    # دمج الفيديوهين جنباً إلى جنب
                    from moviepy.video.VideoClip import CompositeVideoClip
                    final_scene = CompositeVideoClip([
                        clip1_left.set_position((0, 0)),
                        clip2_right.set_position((half_width, 0))
                    ])
                    
                    # حفظ المشهد الإبداعي
                    final_scene.write_videofile(
                        scene_path, 
                        fps=FPS, 
                        codec="libx264",
                        audio_codec="aac",
                        verbose=False,
                        logger=None
                    )
                    
                    # تنظيف الملفات المؤقتة
                    os.remove(video1_path)
                    os.remove(video2_path)
                    
                    print(f"✅ مشهد إبداعي {index+1} (فيديو مزدوج)")
                    return scene_path
                    
                except Exception as e:
                    print(f"⚠️ فشل في إنشاء المشهد المزدوج: {e}")
                    # تنظيف
                    try:
                        os.remove(video1_path)
                        os.remove(video2_path)
                    except:
                        pass
        
        # 2. إذا فشل نظام الفيديو المزدوج، استخدم خلفية سينمائية
        colors = [
            (41, 128, 185), (231, 76, 60), (46, 204, 113),
            (155, 89, 182), (241, 196, 15), (230, 126, 34),
            (52, 152, 219), (26, 188, 156), (142, 68, 173)
        ]
        color = colors[index % len(colors)]
        
        # نص إبداعي للمشهد
        scene_text = f"المشهد {index+1}"
        
        img_path = f"{OUTPUT_DIR}/temp_bg_{index}.jpg"
        self.create_cinematic_background(scene_text, color, img_path)
        
        # تحويل الصورة إلى فيديو
        clip = ImageClip(img_path).set_duration(duration)
        clip = clip.resize((VIDEO_WIDTH, VIDEO_HEIGHT))
        clip.write_videofile(scene_path, fps=FPS, verbose=False, logger=None)
        
        print(f"✅ مشهد إبداعي {index+1} (خلفية سينمائية)")
        return scene_path

    # ========== بناء الفيديو النهائي ==========
    def build_creative_video(self, story_parts, audio_path, output_path):
        """بناء فيديو إبداعي مع انتقالات سينمائية"""
        try:
            print("🎬 بناء الفيديو الإبداعي...")
            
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
            
            # توزيع الوقت على المشاهد (مدة كل مشهد)
            num_scenes = len(story_parts)
            per_scene = max(4, total_duration / num_scenes)
            print(f"⏱️ كل مشهد: {per_scene:.2f} ثانية")
            
            # توليد المشاهد الإبداعية
            scene_paths = []
            for i, part in enumerate(story_parts):
                print(f"🎬 توليد مشهد {i+1}/{num_scenes}: {part[:30]}...")
                scene_path = self.generate_creative_scene(part, i, per_scene)
                scene_paths.append(scene_path)
            
            # تحميل جميع المشاهد
            clips = []
            for path in scene_paths:
                clip = VideoFileClip(path)
                clips.append(clip)
            
            if not clips:
                print("❌ لا توجد مشاهد")
                return False
            
            # دمج المشاهد مع انتقالات سينمائية
            from moviepy.video.compositing.transitions import crossfadein
            
            final_clips = []
            for i, clip in enumerate(clips):
                if i > 0:
                    # إضافة تأثير انتقال عشوائي
                    transition_duration = 0.5
                    clip = clip.crossfadein(transition_duration)
                final_clips.append(clip)
            
            final_video = concatenate_videoclips(final_clips, method="compose")
            
            # إضافة الصوت
            if audio:
                if audio.duration > final_video.duration:
                    audio = audio.subclip(0, final_video.duration)
                elif audio.duration < final_video.duration:
                    repeats = int(final_video.duration / audio.duration) + 1
                    audio = concatenate_audioclips([audio] * repeats)
                    audio = audio.subclip(0, final_video.duration)
                final_video = final_video.set_audio(audio)
            
            # إضافة عنوان إبداعي في البداية
            try:
                title_clip = TextClip(
                    "🎬 قصص مذهلة",
                    fontsize=80,
                    color='white',
                    font='Arial',
                    stroke_color='black',
                    stroke_width=3
                ).set_duration(2)
                title_clip = title_clip.set_position('center').crossfadein(0.5)
                final_video = CompositeVideoClip([final_video, title_clip])
            except:
                pass
            
            # حفظ الفيديو النهائي
            print("💾 حفظ الفيديو الإبداعي...")
            final_video.write_videofile(
                output_path,
                fps=FPS,
                codec="libx264",
                audio_codec="aac",
                threads=2,
                preset="medium",
                verbose=False,
                logger=None
            )
            
            if os.path.exists(output_path) and os.path.getsize(output_path) > 1024:
                size = os.path.getsize(output_path) / (1024 * 1024)
                print(f"✅ تم حفظ الفيديو الإبداعي: {output_path} ({size:.2f} MB)")
                return True
            
            return False
            
        except Exception as e:
            print(f"❌ خطأ في بناء الفيديو الإبداعي: {e}")
            import traceback
            traceback.print_exc()
            return False

    # ========== الوظيفة الرئيسية ==========
    def generate_video(self, topic):
        """توليد فيديو إبداعي كامل"""
        try:
            print(f"🎬 بدء توليد فيديو إبداعي عن: {topic}")
            
            # 1. توليد القصة
            story = self.generate_story(topic)
            print(f"📝 القصة: {story[:100]}...")
            
            # 2. تقسيم القصة إلى مشاهد
            parts = self.split_story(story, 4)
            print(f"📸 المشاهد: {len(parts)}")
            
            # 3. توليد الصوت
            audio_path = f"{OUTPUT_DIR}/voice.mp3"
            self.generate_audio(story, audio_path)
            
            # 4. بناء الفيديو الإبداعي
            video_path = f"{OUTPUT_DIR}/final_video.mp4"
            success = self.build_creative_video(parts, audio_path, video_path)
            
            if success:
                return {
                    "video_path": video_path,
                    "title": f"#shorts {topic}",
                    "description": story + "\n\n#shorts #حقائق #معلومات #إبداع"
                }
            
            return None
            
        except Exception as e:
            print(f"❌ خطأ في توليد الفيديو الإبداعي: {e}")
            return None

    def split_story(self, text, n=4):
        """تقسيم القصة إلى مشاهد"""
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
