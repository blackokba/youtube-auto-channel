"""
long_script.py - كتابة سكريبت فيديو طويل (~15 دقيقة) على مراحل:
  1) مخطط (عنوان + أقسام + نقاط لكل قسم)
  2) كل قسم يُكتب كمشاهد بطلب مستقل، مع سياق القسم السابق لتفادي التكرار
أصغر وحدة هي المشهد (نفس صيغة النسخة القصيرة) فيعمل معها نفس المحرك.
"""
import copy
import math

from src.config import Config
from src.llm import chat_json
from src.logger import Logger
from src.stickman_engine import (ACCESSORIES, CAMERAS, ICON_NAMES, MOUTHS, POSE_NAMES, PROP_NAMES, THEME_NAMES)
from src.stickman_script import _clean, normalize_scene

WORDS_PER_MINUTE = 150
SCENIC = ("room", "outdoor", "city", "lab", "classroom", "sunset", "ocean", "space", "evening")

FORMAT_HINTS = {
    "deep_dive": "A deep dive that explains ONE topic from the basics to surprising details: hook, why it matters, "
                 "how it works step by step, common misunderstandings, practical takeaways, final summary.",
    "myths": "A myth-busting video: several widespread myths about the topic, each one followed by what is actually "
             "true and why people believe the myth. Only use myths that evidence clearly debunks.",
    "story": "A narrated journey told in chapters (discovery, problem, turning point, consequences), "
             "keeping every fact real and well established.",
}

ACCURACY = """ACCURACY IS CRITICAL
- Use only well-established, verifiable facts. Never invent numbers, studies, names, dates or quotes.
- If unsure, leave the detail out or write it carefully ("scientists think ..."). No medical, financial or political advice.
- English only, natural spoken language, short sentences, friendly curious tone. No emojis, no hashtags."""

OUTLINE_SYSTEM = f"""You plan long YouTube explainer videos narrated over animated stickman scenes.
{ACCURACY}

Return ONLY valid JSON:
{{
  "title": "YouTube title, max 90 chars, curiosity-driven, honest (no false clickbait)",
  "description": "2-3 plain sentences describing the video (no hashtags)",
  "tags": ["8-12 lowercase tags"],
  "theme": "light",
  "sections": [
    {{"heading": "short chapter title (max 6 words)", "points": ["3-5 specific, true facts this chapter explains"]}}
  ],
  "bonus_points": ["5 extra surprising true facts related to the topic, one short sentence each"]
}}
Rules: the first section is the hook (a surprising question or fact), the last section is the conclusion/takeaways.
Every fact must be specific enough to be checked. Do not repeat facts across sections."""


def section_system():
    return f"""You write ONE chapter of a long YouTube explainer video as animated stickman scenes.
{ACCURACY}

Each scene = one spoken narration (12-26 words, 5-9 seconds) shown with stickman characters.
Write the whole chapter as 10-16 scenes that cover ALL the given points in a logical order, with concrete details.
Do not repeat what earlier chapters already said. The very first scene of the chapter gets "title" = the chapter heading
(ALL CAPS, max 5 words, use | for a line break). Do NOT write a "like and subscribe" line.

Return ONLY valid JSON:
{{
  "bg_visual": "one-sentence description of a wide background illustration that fits this chapter (no people, no text)",
  "scenes": [
    {{
      "narration": "spoken text",
      "chars": [{{"pose": "...", "accessory": "optional"}}],
      "theme": "place (one of {list(SCENIC)})",
      "props": ["optional, up to 2"],
      "board": "ONLY with theme classroom: 1-2 short ALL CAPS lines separated by |, max 18 chars each",
      "bubble": "optional, max 4 words ALL CAPS (never together with title or board)",
      "bubble_kind": "say or think", "bubble_who": 0,
      "icons": ["optional, up to 2"],
      "camera": "in or out or none",
      "visual": "OPTIONAL: for about 1 scene in 4, a description (max 25 words) of a full-screen illustration that shows the idea; no text/letters in the picture"
    }}
  ]
}}

ALLOWED VALUES (anything else is ignored)
- pose: {list(POSE_NAMES)}
- accessory: {list(ACCESSORIES)}   mouth: {list(MOUTHS)}   icons: {list(ICON_NAMES)}   props: {list(PROP_NAMES)}
- "chars" has 1 character, or 2 for conversations/reactions (left faces right, right faces left).
- Choose poses, places and icons that MATCH what the narration says. Vary poses: never the same pose in 3 scenes in a row.
- Use theme classroom + board for scenes that explain a key concept; keep one place for neighbouring scenes unless the story moves."""


def _validate_outline(data):
    if not isinstance(data, dict):
        return None
    secs = data.get("sections")
    if not isinstance(secs, list) or len(secs) < 4:
        return None
    clean = []
    for s in secs[:14]:
        if not isinstance(s, dict):
            continue
        heading = _clean(s.get("heading"), 60)
        points = [_clean(p, 200) for p in (s.get("points") or []) if str(p).strip()][:6]
        if heading and points:
            clean.append({"heading": heading, "points": points})
    if len(clean) < 4:
        return None
    return {
        "title": _clean(data.get("title"), 95) or "A deep dive you will not forget",
        "description": str(data.get("description") or "").strip()[:700],
        "tags": [_clean(t, 30).lower().lstrip("#") for t in (data.get("tags") or []) if str(t).strip()][:12],
        "theme": data.get("theme") if data.get("theme") in THEME_NAMES else "light",
        "sections": clean,
        "bonus_points": [_clean(p, 200) for p in (data.get("bonus_points") or []) if str(p).strip()][:6],
    }


def _validate_section(data):
    if not isinstance(data, dict) or not isinstance(data.get("scenes"), list):
        return None
    scenes = []
    for sc in data["scenes"]:
        out = normalize_scene(sc)
        if out:
            scenes.append(out)
    if len(scenes) < 6:
        return None
    return {"bg_visual": _clean(data.get("bg_visual"), 220), "scenes": scenes}


def _outline(topic, format_type, n_sections):
    hint = FORMAT_HINTS.get(format_type, FORMAT_HINTS["deep_dive"])
    user = (f"Topic: {topic}\nVideo type: {format_type} - {hint}\n"
            f"Plan exactly {n_sections} sections for a video of about {Config.LONG_TARGET_MINUTES} minutes. "
            f"Return the JSON now.")
    return chat_json(OUTLINE_SYSTEM, user, _validate_outline, max_tokens=3000, temperature=0.6)


def _section(topic, outline, idx, heading, points, previous_tail, target_words):
    n = len(outline["sections"])
    role = ("This is the opening hook chapter: start with a surprising question or fact." if idx == 0 else
            "This is the final chapter: summarize the key takeaways clearly and end memorably." if idx == n - 1 else
            "This is a middle chapter.")
    prev = "\n".join(f"- {t}" for t in previous_tail) or "- (none, this is the beginning)"
    done = ", ".join(s["heading"] for s in outline["sections"][:idx]) or "(none)"
    user = (f"Video topic: {topic}\nVideo title: {outline['title']}\n"
            f"Chapter {idx + 1} of {n}: {heading}\n{role}\n"
            f"Points to cover (all of them):\n" + "\n".join(f"- {p}" for p in points) + "\n"
            f"Chapters already done: {done}\nLast narration lines before this chapter:\n{prev}\n"
            f"Target length: about {target_words} words of narration in total.\nWrite the JSON now.")
    return chat_json(section_system(), user, _validate_section, max_tokens=4500, temperature=0.7)


def _words(scenes):
    return sum(len(s["narration"].split()) for s in scenes)


def write_long_script(topic, format_type="deep_dive"):
    """
    يرجّع dict: {title, description, tags, theme, sections:[{heading, bg_visual, scenes}], scenes:[...مسطّحة...]}
    أو None لو فشلت كتابة المخطط أو عدد كافٍ من الأقسام.
    """
    target_words = int(Config.LONG_TARGET_MINUTES * WORDS_PER_MINUTE)
    n_sections = max(5, min(12, round(Config.LONG_TARGET_MINUTES * 60 / 95)))
    Logger.info(f"Writing long script: {Config.LONG_TARGET_MINUTES} min ~ {target_words} words, {n_sections} sections")

    outline = _outline(topic, format_type, n_sections)
    if not outline:
        Logger.error("Could not write the outline with any provider")
        return None
    per_section = target_words // len(outline["sections"])
    Logger.info(f"Outline: {outline['title']} ({len(outline['sections'])} sections)")

    sections, tail = [], []
    for i, sec in enumerate(outline["sections"]):
        Logger.info(f"[{i + 1}/{len(outline['sections'])}] Writing chapter: {sec['heading']}")
        res = _section(topic, outline, i, sec["heading"], sec["points"], tail, per_section)
        if not res:
            Logger.warning(f"Chapter '{sec['heading']}' failed - skipping it")
            continue
        sections.append({"heading": sec["heading"], **res})
        tail = [s["narration"] for s in res["scenes"][-2:]]

    if len(sections) < max(4, len(outline["sections"]) - 2):
        Logger.error(f"Too many chapters failed ({len(sections)}/{len(outline['sections'])})")
        return None

    # لو النص أقصر من الهدف بكثير نضيف قسم "حقائق إضافية" (حتى مرتين)
    total = sum(_words(s["scenes"]) for s in sections)
    extra_pts = list(outline["bonus_points"])
    bonus = 0
    while total < 0.8 * target_words and extra_pts and bonus < 2:
        pts, extra_pts = extra_pts[:3], extra_pts[3:]
        Logger.info(f"Script is short ({total}/{target_words} words) - adding a bonus chapter")
        outline["sections"].insert(len(sections) - 1, {"heading": "More surprising facts", "points": pts})
        res = _section(topic, outline, len(sections) - 1, "More surprising facts", pts, tail, per_section)
        if not res:
            break
        sections.insert(len(sections) - 1, {"heading": "More surprising facts", **res})
        total += _words(res["scenes"])
        bonus += 1

    return assemble(outline["title"], outline["description"], outline["tags"], outline["theme"], sections)


def assemble(title, description, tags, theme, sections):
    """يسطّح الأقسام إلى قائمة مشاهد، ويحفظ رقم القسم لكل مشهد."""
    flat = []
    for si, sec in enumerate(sections):
        for k, sc in enumerate(sec["scenes"]):
            sc = copy.deepcopy(sc)
            sc["section"] = si
            sc["section_start"] = (k == 0)
            if k == 0:
                if not sc.get("title"):
                    sc["title"] = sec["heading"].upper()[:44]
                sc.pop("bubble", None)      # العنوان لا يجتمع مع الفقاعة أو السبورة
                sc.pop("board", None)
            flat.append(sc)
    tags = list(tags or [])
    if "stickman" not in tags:
        tags.append("stickman")
    return {"title": title, "description": description, "tags": tags[:15], "theme": theme or "light",
            "sections": sections, "scenes": flat}


def bank_compilation():
    """للاختبار بلا إنترنت: يجمع القصص الجاهزة كأقسام فيديو واحد (~4 دقائق)."""
    from src.stickman_bank import STORIES
    sections = [{"heading": s["title"].rstrip("?"), "bg_visual": "", "scenes": copy.deepcopy(s["scenes"])}
                for s in STORIES]
    return assemble("Five Everyday Science Mysteries Explained", "Short explanations of everyday science.",
                    ["science", "facts", "explained"], "light", sections)
