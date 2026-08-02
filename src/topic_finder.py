"""
topic_finder.py - يختار موضوع الفيديو: يحاول أولاً عبر Groq AI (موضوع جديد وجذاب)،
وإلا يرجع لقائمة topics.txt الاحتياطية، مع تجنب التكرار.
"""
import random

from src.groq_integration import suggest_ai_topic
from src.logger import Logger


def find_topic(language, static_topics, used_for_lang):
    """
    language: كود اللغة (en, fr, ...)
    static_topics: قائمة المواضيع الاحتياطية من topics.txt
    used_for_lang: المواضيع لي سبق استعمالها بهاد اللغة
    """
    ai_topic = suggest_ai_topic(language, exclude_topics=used_for_lang)
    if ai_topic and ai_topic not in used_for_lang:
        Logger.success(f"AI topic ({language}): {ai_topic}")
        return ai_topic

    available = [t for t in static_topics if t not in used_for_lang]
    if not available:
        available = static_topics

    topic = random.choice(available) if available else "Amazing facts about space"
    Logger.info(f"Fallback topic ({language}): {topic}")
    return topic
