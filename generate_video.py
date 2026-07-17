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

VOICE = "ar-SA-HamedNeural"  # صوت عربي رجالي طبيعي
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
        r =
