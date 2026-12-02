"""
stickman_script.py - الـ prompt المشترك لمزودي الذكاء الاصطناعي (Groq / Gemini / OpenAI)
لكتابة قصة ستيك مان على شكل مشاهد، ودالة تحقق/تنظيف تضمن أن المخرج صالح للمحرك.
"""
import json

from src.logger import Logger

from src.stickman_engine import (ACCESSORIES, CAMERAS, ICON_NAMES, MOUTHS, POSE_NAMES,
                                 PROP_NAMES, THEME_NAMES)

FORMAT_HINTS = {
    "explainer": "Answer ONE curiosity question (\"Why/How ...?\") step by step, "
                 "one clear idea per scene, ending with the key takeaway.",
    "myth": "Start from a very common MYTH, then reveal what is actually true and why. "
            "Only use myths that science or history has clearly debunked.",
    "story": "Tell a tiny true-to-life story or situation with two characters talking or "
             "reacting (use 2 chars in several scenes), with a surprising real fact at the end.",
}

SYSTEM_PROMPT = f"""You are a careful researcher and scriptwriter for a YouTube Shorts channel \
of animated STICKMAN explainer videos (clean cartoon stick figures, big captions, friendly \
voice-over). You write the whole video as a JSON list of scenes.

ACCURACY IS CRITICAL
- Only use facts that are well established and verifiable. Never invent numbers, studies or quotes.
- If unsure about a detail, leave it out or phrase it carefully ("scientists think ...").
- Keep it safe and non-controversial. No medical, financial or political advice.

WRITING RULES
- English only. Natural spoken language, short sentences, friendly and curious tone.
- 6 to 8 scenes. Each scene "narration" is 10 to 22 words (about 4-8 seconds of speech).
- Scene 1 is a hook that makes people want to keep watching. The last scene is a punchy takeaway.
  Do NOT write a "like and subscribe" scene - an outro is added automatically.
- No emojis, no hashtags inside narration. No filler. Every sentence must teach something.
- Vary the visuals: do not use the same pose in two consecutive scenes.

OUTPUT: ONLY valid JSON (no markdown fences, no comments) with exactly these keys:
{{
  "title": "YouTube title, max 90 chars, curiosity-driven, no clickbait lies",
  "description": "1-2 plain sentences, then a new line with 3 lowercase hashtags including #shorts",
  "tags": ["6-10 lowercase tags, include shorts"],
  "theme": "light" (default background for scenes that don't set their own),
  "scenes": [
    {{
      "narration": "spoken text for this scene",
      "chars": [{{"pose": "...", "accessory": "optional", "mouth": "optional"}}],
      "title": "optional big headline, ALL CAPS, max 6 words, use | for a line break (scene 1 only)",
      "theme": "the PLACE where this scene happens (see PLACES below)",
      "props": ["optional, up to 2 objects standing in the scene"],
      "board": "ONLY when theme is classroom: 1-2 short ALL CAPS lines separated by |, max 20 chars each",
      "camera": "in" or "out" or "none" (optional),
      "bubble": "optional short speech bubble, max 4 words, ALL CAPS (not allowed together with title or board)",
      "bubble_kind": "say" or "think",
      "bubble_who": 0 or 1,
      "icons": ["optional, up to 2 icon names"]
    }}
  ]
}}

PLACES (scene "theme"): room, outdoor, city, lab, classroom, sunset, ocean, space, evening
  - Pick the place that fits what the narration talks about (ocean for sea animals, space for planets,
    lab for chemistry/experiments, classroom for explaining a concept with a board, outdoor for nature/weather,
    city for people/society, room for everyday life/body/sleep, evening for night, sunset for sunsets).
  - Stay in the same place for consecutive scenes unless the story moves; use "classroom" with a "board"
    for the scenes that explain the key concept.

ALLOWED VALUES (anything else is ignored)
- pose: {list(POSE_NAMES)}
  (laugh/tickle/tickle_self/cold/sleep/angry/walk/run are special: use them only when they match the story)
- accessory: {list(ACCESSORIES)}   mouth: {list(MOUTHS)}
- icons: {list(ICON_NAMES)}
- props: {list(PROP_NAMES)}
- "chars" has 1 character (solo) or 2 characters (duo: left one faces right, right one faces left).
  Use duo for conversations, reactions and interactions. Use "bubble_who" to choose who speaks.
- Choose poses and icons that MATCH what the narration says (e.g. "shock" for a surprise,
  "think" + a "bulb" for an insight, "point" when explaining something, "cold" + "snow" for cold).
"""


def build_user_prompt(topic, format_type):
    hint = FORMAT_HINTS.get(format_type, FORMAT_HINTS["explainer"])
    return (
        f"Topic: {topic}\n"
        f"Video style: {format_type} - {hint}\n\n"
        f"Write the JSON now. Make it accurate, specific and fun to watch."
    )


def parse_json(raw):
    """يستخرج أول كائن JSON من رد النموذج حتى لو لفّه بـ ``` أو نص زائد."""
    raw = (raw or "").strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        if raw.lower().startswith("json"):
            raw = raw[4:]
    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("no JSON object in model output")
    return json.loads(raw[start:end + 1])


def _clean(value, limit):
    return " ".join(str(value or "").split())[:limit]


def normalize_scene(sc):
    """ينظّف وصف مشهد واحد. يرجّع dict صالحًا أو None لو النص غير صالح."""
    if not isinstance(sc, dict):
        return None
    narration = _clean(sc.get("narration"), 280)
    if not (4 <= len(narration.split()) <= 60):
        return None

    chars_in = sc.get("chars")
    if not isinstance(chars_in, list) or not chars_in:
        chars_in = [{"pose": sc.get("pose", "talk")}]
    chars = []
    for c in chars_in[:2]:
        if isinstance(c, str):
            c = {"pose": c}
        if not isinstance(c, dict):
            c = {}
        ch = {"pose": c.get("pose") if c.get("pose") in POSE_NAMES else "talk"}
        if c.get("accessory") in ACCESSORIES:
            ch["accessory"] = c["accessory"]
        if c.get("mouth") in MOUTHS:
            ch["mouth"] = c["mouth"]
        chars.append(ch)

    out = {"narration": narration, "chars": chars}
    props = [p for p in (sc.get("props") or []) if p in PROP_NAMES][:2]
    if props:
        out["props"] = props
    if sc.get("camera") in CAMERAS:
        out["camera"] = sc["camera"]
    board = _clean(sc.get("board"), 44)
    icons = [i for i in (sc.get("icons") or []) if i in ICON_NAMES][:3]
    bubble = _clean(sc.get("bubble"), 36)
    title = _clean(sc.get("title"), 44)
    if board and sc.get("theme") == "classroom":
        out["board"] = board
        bubble = ""
        icons = []
    if bubble and not title:
        out["bubble"] = bubble
        out["bubble_kind"] = "think" if sc.get("bubble_kind") == "think" else "say"
        try:
            out["bubble_who"] = max(0, min(int(sc.get("bubble_who", 0)), len(chars) - 1))
        except (TypeError, ValueError):
            out["bubble_who"] = 0
        icons = icons[:2]
    if icons:
        out["icons"] = icons
    if title:
        out["title"] = title
    if sc.get("theme") in THEME_NAMES:
        out["theme"] = sc["theme"]
    visual = _clean(sc.get("visual"), 200)       # وصف رسمة كاملة الشاشة (للنسخة الطويلة)
    if visual:
        out["visual"] = visual
    return out


def normalize_script(data):
    """
    يتحقق من المخرج وينظّفه (يستبدل القيم غير المعروفة بقيم آمنة، ويتجاوز المشاهد المعيبة).
    يرجّع dict جاهز للمحرك، أو None لو الهيكل غير صالح (مع تسجيل السبب).
    """
    if not isinstance(data, dict):
        Logger.warning("Stickman script rejected: response is not a JSON object")
        return None
    scenes_in = data.get("scenes")
    if not isinstance(scenes_in, list):
        Logger.warning("Stickman script rejected: no 'scenes' list")
        return None

    theme = data.get("theme") if data.get("theme") in THEME_NAMES else "light"
    scenes = []
    for sc in scenes_in[:14]:
        out = normalize_scene(sc)
        if out is not None:
            scenes.append(out)
    scenes = scenes[:12]
    if len(scenes) < 4:
        Logger.warning(f"Stickman script rejected: only {len(scenes)} valid scenes out of {len(scenes_in)}")
        return None

    title = _clean(data.get("title"), 95) or "Amazing facts you didn't know"
    description = str(data.get("description") or "").strip()[:900]
    if "#shorts" not in description.lower():
        description = (description + "\n#shorts #facts #learning").strip()
    tags = [_clean(t, 30).lower().lstrip("#") for t in (data.get("tags") or []) if str(t).strip()][:10]
    if "shorts" not in tags:
        tags.insert(0, "shorts")

    return {"title": title, "description": description, "tags": tags,
            "theme": theme, "scenes": scenes}
