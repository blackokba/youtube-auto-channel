import random
import textwrap
import requests
import edge_tts
import asyncio
from moviepy.editor import (
    AudioFileClip, ImageClip, CompositeVideoClip,
    concatenate_videoclips
)
from PIL import Image
import os

VOICE = "ar-SA-HamedNeural"
OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)


def pick_topic():
    with open("topics.txt", "r", encoding="utf-8") as f:
        topics = [line.strip() for line in f if line.strip()]
    return random.choice(topics)


def generate_script(topic):
    prompt = (
        f"اكتب نص قصير جداً (30-40 ثانية قراءة، حوالي 70-90 كلمة) "
        f"بالعربية الفصحى المبسطة عن: {topic}. "
        f"يجب أن يبدأ بجملة مثيرة تجذب الانتباه خلال أول 3 ثوانٍ، "
        f"ويكون مقسماً لـ 3 أفكار بصرية قصيرة قابلة للتحويل لصور. "
        f"لا تكتب عناوين أو رموز، فقط النص المتصل."
    )
    url = "https://text.pollinations.ai/" + requests.utils.quote(prompt)
    r = requests.get(url, timeout=60)
    r.raise_for_status()
    return r.text.strip()


async def generate_audio(text, path):
    communicate = edge_tts.Communicate(text, VOICE)
    await communicate.save(path)


def generate_images(topic, script_text, n=3):
    sentences = textwrap.wrap(script_text, width=len(script_text) // n + 1)
    image_paths = []
    for i, sentence in enumerate(sentences[:n]):
        prompt = f"{topic}, {sentence}, cinematic, high detail, vertical"
        url = (
            "https://image.pollinations.ai/prompt/"
            + requests.utils.quote(prompt)
            + "?width=1080&height=1920&nologo=true"
        )
        img_path = f"{OUTPUT_DIR}/img_{i}.jpg"
        r = requests.get(url, timeout=90)
        r.raise_for_status()
        with open(img_path, "wb") as f:
            f.write(r.content)
        image_paths.append(img_path)
    return image_paths


def ken_burns_clip(image_path, duration):
    img = Image.open(image_path)
    clip = ImageClip(image_path).set_duration(duration)
    clip = clip.resize(lambda t: 1 + 0.04 * t)
    clip = clip.set_position("center")
    return clip


def build_video(image_paths, audio_path, output_path):
    audio = AudioFileClip(audio_path)
    total_duration = audio.duration
    per_image = total_duration / len(image_paths)
    clips = [ken_burns_clip(p, per_image) for p in image_paths]
    video = concatenate_videoclips(clips, method="compose")
    video = video.set_audio(audio)
    video = video.resize((1080, 1920))
    video.write_videofile(
        output_path, fps=30, codec="libx264", audio_codec="aac"
    )


def main():
    topic = pick_topic()
    print(f"الموضوع المختار: {topic}")

    script_text = generate_script(topic)
    print("تم توليد النص:", script_text[:80], "...")

    audio_path = f"{OUTPUT_DIR}/voice.mp3"
    asyncio.run(generate_audio(script_text, audio_path))
    print("تم توليد الصوت")

    image_paths = generate_images(topic, script_text)
    print("تم توليد الصور:", image_paths)

    video_path = f"{OUTPUT_DIR}/final_video.mp4"
    build_video(image_paths, audio_path, video_path)
    print("تم إنشاء الفيديو:", video_path)

    with open(f"{OUTPUT_DIR}/title.txt", "w", encoding="utf-8") as f:
        f.write(topic)
    with open(f"{OUTPUT_DIR}/description.txt", "w", encoding="utf-8") as f:
        f.write(script_text)


if __name__ == "__main__":
    main()
