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
from config import Config
from src.logger import Logger

try:
    from src.gemini_integration import GeminiStoryGenerator
    GEMINI_AVAILABLE = True
except:
    GEMINI_AVAILABLE = False
    Logger.warning("Gemini integration not available")

Config.create_directories()

class VideoGenerator:
    def __init__(self):
        self.pexels_api_key = Config.PEXELS_API_KEY
        self.use_gemini = GEMINI_AVAILABLE and Config.GEMINI_API_KEY
        
        if self.use_gemini:
            self.gemini = GeminiStoryGenerator()
            Logger.success("AI Story Generator initialized")
        else:
            Logger.warning("Using default story templates (Gemini not configured)")
    
    def generate_story(self, topic):
        """Generate story using Gemini AI or default templates"""
        
        # Try Gemini first if available
        if self.use_gemini:
            try:
                story = self.gemini.generate_story(
                    topic,
                    language=Config.LANGUAGE,
                    duration=Config.VIDEO_DURATION
                )
                if story:
                    return story
            except Exception as e:
                Logger.warning(f"Gemini generation failed, falling back to templates: {e}")
        
        # Fallback to default stories
        stories = {
            "حقيقة غريبة عن جسم الإنسان": "هل تعلم أن جسم الإنسان يحتوي على 206 عظام؟ لكن الأطفال يولدون بـ 300 عظمة تنصهر تدريجياً مع النمو. كل يوم يموت حوالي 30 مليار خلية في جسدك وتُستبدل بخلايا جديدة. دماغك يزن حوالي 1.4 كيلوغرام فقط لكنه يستهلك 20% من طاقة الجسد. معدل ضربات قلبك يتغير تبعاً لموسيقى تستمع إليها. أذناك وأنفك يستمران في النمو طوال حياتك!",
            
            "حادثة غامضة لم تُحل حتى الآ��": "في عام 1872، اختفت سفينة ماري سيليست في المحيط الأطلسي دون أي سبب واضح. عُثر على السفينة طافية بدون أي شخص على متنها. جميع حاجياتهم وأموالهم كانت موجودة. لم يُعرف أين ذهب الطاقم. اختفوا دون أن يتركوا أي أثر. تبقى هذه الحادثة لغزاً يحير العلماء والمؤرخين حتى يومنا هذا.",
            
            "حيوان نادر له قدرات خارقة": "الأخطبوط لديه ثلاثة قلوب ودم أزرق اللون. يمكنه تغيير لونه وشكله في ثوان معدودة. لديه 8 أذرع تحتوي على آلاف الماصات التي يمكنها شم الروائح والتذوق. يمكن للأخطبوط الهروب من زجاجة مغلقة بتمامها. دماغه موزع في أذرعه وليس في الرأس فقط. يستطيع حل الألغاز المعقدة والتعلم من الأخطاء.",
            
            "اختراع غريب غيّر التاريخ": "الورق اختراع صيني قديم غيّر مسار التاريخ بالكامل. قبل الورق، كانت الكتابة على العاج والحجر والخشب. ا��صينيون اخترعوا الورق من لحاء الشجر حوالي عام 105 ميلادي. انتشر الورق إلى بقية العالم تدريجياً عبر طريق الحرير. بدون الورق ما كنا لنصل إلى هذا التقدم الحضاري.",
            
            "ظاهرة طبيعية نادرة الحدوث": "الشفق القطبي ظاهرة طبيعية مذهلة تحدث في المناطق القطبية. تنتج عن تفاعل الرياح الشمسية مع المجال المغناطيسي للأرض. تحدث في الطبقة العليا من الغلاف الجوي. الألوان الخضراء والحمراء والأرجوانية تتراقص في السماء. رؤية الشفق القطبي حلم يسعى إليه الكثير من الناس.",
        }
        
        for key, value in stories.items():
            if key in topic or topic in key:
                return value
        
        return f"هل تعلم أن {topic}؟ هذه حقيقة مذهلة تستحق الاكتشاف. تابع الفيديو لتعرف المزيد من التفاصيل المثيرة حول هذا الموضوع الرائع والمثير للاهتمام."
    
    async def generate_audio_edge(self, text, path):
        """Generate audio using Edge-TTS"""
        try:
            Logger.info("Generating natural voice audio...")
            lang_code = Config.get_language_code()
            
            # Get appropriate voice for language
            voice_map = {
                "ar-SA": "ar-SA-HamedNeural",
                "en-US": "en-US-AriaNeural",
                "es-ES": "es-ES-AlvaroNeural",
                "fr-FR": "fr-FR-HenriNeural",
                "de-DE": "de-DE-ConradNeural",
            }
            
            voice = voice_map.get(lang_code, "ar-SA-HamedNeural")
            
            communicate = edge_tts.Communicate(text, voice)
            await communicate.save(path)
            
            if os.path.exists(path) and os.path.getsize(path) > 1024:
                Logger.success("Natural voice audio generated")
                return True
        except Exception as e:
            Logger.warning(f"Edge-TTS failed: {e}")
        return False
    
    def generate_audio_gtts(self, text, path):
        """Generate audio using gTTS"""
        try:
            Logger.info("Generating audio (gTTS)...")
            tts = gTTS(text=text, lang=Config.LANGUAGE, slow=False)
            tts.save(path)
            
            if os.path.exists(path) and os.path.getsize(path) > 1024:
                Logger.success("Audio generated")
                return True
        except Exception as e:
            Logger.error(f"gTTS failed: {e}")
        return False
    
    def generate_audio(self, text, path):
        """Generate audio with fallback"""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            if loop.run_until_complete(self.generate_audio_edge(text, path)):
                return True
        finally:
            loop.close()
        
        return self.generate_audio_gtts(text, path)
    
    def search_pexels(self, query):
        """Search for images from Pexels"""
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
            Logger.warning(f"Pexels search failed: {e}")
        
        return []
    
    def download_image(self, url, path):
        """Download image from URL"""
        try:
            response = requests.get(url, timeout=30)
            if response.status_code == 200:
                with open(path, 'wb') as f:
                    f.write(response.content)
                return True
        except Exception as e:
            Logger.warning(f"Image download failed: {e}")
        return False
    
    def create_background(self, text, color, output_path):
        """Create colored background with text"""
        img = Image.new('RGB', (Config.VIDEO_WIDTH, Config.VIDEO_HEIGHT), color=color)
        draw = ImageDraw.Draw(img)
        
        # Add decorative circles
        for _ in range(4):
            x = random.randint(100, Config.VIDEO_WIDTH-100)
            y = random.randint(100, Config.VIDEO_HEIGHT-100)
            r = random.randint(100, 400)
            draw.ellipse([x-r, y-r, x+r, y+r], fill=(255, 255, 255, 30))
        
        # Load font
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 60)
        except:
            font = ImageFont.load_default()
        
        # Text wrapping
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
        
        # Draw text
        y_pos = (Config.VIDEO_HEIGHT - len(lines) * 80) // 2
        for line in lines:
            try:
                bbox = draw.textbbox((0, 0), line, font=font)
                text_width = bbox[2] - bbox[0]
                x_pos = (Config.VIDEO_WIDTH - text_width) // 2
            except:
                x_pos = 100
            
            draw.text((x_pos+3, y_pos+3), line, fill=(0, 0, 0), font=font)
            draw.text((x_pos, y_pos), line, fill=(255, 255, 255), font=font)
            y_pos += 80
        
        img.save(output_path, 'JPEG', quality=90)
        return output_path
    
    def generate_images(self, topic, num_images=4):
        """Generate images for the video"""
        image_paths = []
        colors = [
            (41, 128, 185), (231, 76, 60), (46, 204, 113),
            (155, 89, 182), (241, 196, 15), (230, 126, 34),
            (52, 152, 219), (26, 188, 156)
        ]
        
        parts = self.split_text(topic, num_images)
        
        for i in range(num_images):
            img_path = f"{Config.OUTPUT_DIR}/img_{i}.jpg"
            success = False
            
            # Try to download from Pexels
            photos = self.search_pexels(topic)
            if photos and i < len(photos):
                photo = photos[i]
                url = photo.get("src", {}).get("large")
                if url and self.download_image(url, img_path):
                    try:
                        img = Image.open(img_path)
                        img = img.resize((Config.VIDEO_WIDTH, Config.VIDEO_HEIGHT), Image.Resampling.LANCZOS)
                        img.save(img_path, 'JPEG', quality=85)
                        image_paths.append(img_path)
                        Logger.info(f"Image {i+1} from Pexels")
                        success = True
                    except:
                        pass
            
            # Create colored background if download failed
            if not success:
                Logger.info(f"Creating colored background {i+1}")
                color = colors[i % len(colors)]
                text = parts[i] if i < len(parts) else topic
                self.create_background(text, color, img_path)
                image_paths.append(img_path)
                Logger.success(f"Background {i+1} created")
        
        return image_paths
    
    def split_text(self, text, n=4):
        """Split text into parts"""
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
        """Create video clip"""
        try:
            img = Image.open(image_path)
            img = img.resize((Config.VIDEO_WIDTH, Config.VIDEO_HEIGHT), Image.Resampling.LANCZOS)
            temp = image_path.replace('.jpg', '_r.jpg')
            img.save(temp, 'JPEG', quality=85)
            return ImageClip(temp).set_duration(duration)
        except:
            return ColorClip(size=(Config.VIDEO_WIDTH, Config.VIDEO_HEIGHT), color=(0, 0, 0), duration=duration)
    
    def build_video(self, image_paths, audio_path, output_path):
        """Build final video"""
        try:
            Logger.info("Building video...")
            
            if not image_paths:
                return False
            
            audio = None
            if os.path.exists(audio_path) and os.path.getsize(audio_path) > 1024:
                try:
                    audio = AudioFileClip(audio_path)
                    total_duration = audio.duration
                    Logger.info(f"Audio duration: {total_duration:.2f} seconds")
                except:
                    total_duration = Config.VIDEO_DURATION
            else:
                total_duration = Config.VIDEO_DURATION
                Logger.warning("Audio not found, using default duration")
            
            if total_duration < 15:
                total_duration = 30
                Logger.info(f"Increasing duration to {total_duration} seconds")
            
            per_image = max(5, total_duration / len(image_paths))
            Logger.info(f"Each image: {per_image:.2f} seconds")
            
            clips = []
            for i, path in enumerate(image_paths):
                Logger.info(f"Creating clip {i+1}/{len(image_paths)}")
                clip = self.create_clip(path, per_image)
                clips.append(clip)
            
            if not clips:
                return False
            
            video = concatenate_videoclips(clips, method="compose")
            
            if audio:
                if audio.duration > video.duration:
                    audio = audio.subclip(0, video.duration)
                elif audio.duration < video.duration:
                    from moviepy.audio.AudioClip import concatenate_audioclips
                    repeats = int(video.duration / audio.duration) + 1
                    audio = concatenate_audioclips([audio] * repeats)
                    audio = audio.subclip(0, video.duration)
                video = video.set_audio(audio)
            
            Logger.info("Saving video...")
            quality = Config.get_quality_settings()
            
            video.write_videofile(
                output_path,
                fps=Config.VIDEO_FPS,
                codec="libx264",
                audio_codec="aac" if audio else None,
                threads=2,
                preset=quality["preset"],
                verbose=False,
                logger=None
            )
            
            if os.path.exists(output_path) and os.path.getsize(output_path) > 1024:
                size = os.path.getsize(output_path) / (1024 * 1024)
                Logger.success(f"Video saved: {output_path} ({size:.2f} MB)")
                return True
            
            return False
        
        except Exception as e:
            Logger.error(f"Error building video: {e}")
            return False
    
    def generate_video(self, topic):
        """Generate complete video"""
        try:
            Logger.info(f"Generating video for topic: {topic}")
            
            story = self.generate_story(topic)
            Logger.info(f"Story: {story[:100]}...")
            Logger.info(f"Story length: {len(story)} characters")
            
            audio_path = f"{Config.OUTPUT_DIR}/voice.mp3"
            self.generate_audio(story, audio_path)
            
            image_paths = self.generate_images(topic, 4)
            Logger.info(f"Generated {len(image_paths)} images")
            
            if not image_paths:
                return None
            
            video_path = f"{Config.OUTPUT_DIR}/final_video.mp4"
            success = self.build_video(image_paths, audio_path, video_path)
            
            if success:
                return {
                    "video_path": video_path,
                    "title": f"#shorts {topic}",
                    "description": story + "\n\n#shorts #حقائق #معلومات"
                }
            
            return None
        
        except Exception as e:
            Logger.error(f"Error generating video: {e}")
            return None
