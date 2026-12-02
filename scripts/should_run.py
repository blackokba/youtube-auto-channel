#!/usr/bin/env python3
"""
should_run.py - حارس الجدولة (مكتبة بايثون القياسية فقط، يعمل قبل تثبيت أي شيء).

GitHub قد يؤخر أو يتخطى التشغيلات المجدولة، لذلك نجدول ثلاث محاولات لكل موعد.
هذا السكربت يقرر نوع الفيديو من ساعة UTC، ويتخطى المحاولة إن كان فيديو من النوع نفسه
قد نُشر بالفعل في نافذة اليوم (حسب data/uploaded_videos.json).

النوافذ (UTC):  06-12 Short الصباح | 12-18 فيديو طويل | 18-24 Short الليل
المخرجات (سطران يُلحقان بـ $GITHUB_OUTPUT):  kind=short|long   skip=true|false
"""
import json
import os
import sys
from datetime import datetime

HISTORY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "uploaded_videos.json")


def slot(now):
    h = now.hour
    if 12 <= h < 18:
        return "long", 12
    if h >= 18:
        return "short", 18
    return "short", 0 if h < 6 else 6


def already_published(kind, start, now, history):
    for item in history:
        try:
            when = datetime.fromisoformat(str(item.get("uploaded_at", "")))
        except ValueError:
            continue
        if when.tzinfo is not None:
            when = when.replace(tzinfo=None)
        is_short = "/shorts/" in str(item.get("url", ""))
        if (kind == "short") == is_short and start <= when <= now:
            return True
    return False


def main():
    now = datetime.fromisoformat(os.environ["SHOULD_RUN_NOW"]) if os.environ.get("SHOULD_RUN_NOW") else datetime.utcnow()
    kind, start_h = slot(now)
    start = now.replace(hour=start_h, minute=0, second=0, microsecond=0)
    history = []
    if os.path.exists(HISTORY):
        try:
            with open(HISTORY, "r", encoding="utf-8") as f:
                history = json.load(f)
        except Exception:
            history = []
    skip = already_published(kind, start, now, history)
    print(f"kind={kind}")
    print(f"skip={'true' if skip else 'false'}")
    print(f"slot {kind} since {start.isoformat()}: {'already published - skipping' if skip else 'running'}", file=sys.stderr)


if __name__ == "__main__":
    main()
