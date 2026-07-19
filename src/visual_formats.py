import os
from PIL import Image, ImageDraw

from .logger import Logger
from .render_utils import get_font, draw_wrapped_text, decorative_circles, wrap_text
from .video_constants import VIDEO_WIDTH, VIDEO_HEIGHT, OUTPUT_DIR

PALETTE = [
    (41, 128, 185), (231, 76, 60), (46, 204, 113), (155, 89, 182),
    (241, 196, 15), (230, 126, 34), (52, 152, 219), (26, 188, 156),
]


def _new_canvas(color):
    img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), color=color)
    draw = ImageDraw.Draw(img, "RGBA")
    decorative_circles(draw, VIDEO_WIDTH, VIDEO_HEIGHT)
    return img, draw


def _save(img, name):
    path = os.path.join(OUTPUT_DIR, name)
    img.convert("RGB").save(path, "JPEG", quality=90)
    return path


# --------------------------------------------------------------------- #
# Quiz: question -> options -> reveal
# --------------------------------------------------------------------- #
def render_quiz_frames(content):
    frames = []

    img, draw = _new_canvas(PALETTE[0])
    draw_wrapped_text(draw, "QUIZ TIME", get_font(48), 80, 250, VIDEO_WIDTH - 160)
    draw_wrapped_text(draw, content["question"], get_font(60), 80, VIDEO_HEIGHT // 2, VIDEO_WIDTH - 160)
    frames.append(_save(img, "quiz_1.jpg"))

    img, draw = _new_canvas(PALETTE[1])
    labels = ["A", "B", "C", "D"]
    y = 480
    for i, opt in enumerate(content["options"][:4]):
        draw_wrapped_text(draw, f"{labels[i]}. {opt}", get_font(46), 80, y, VIDEO_WIDTH - 160, align_center=False)
        y += 260
    frames.append(_save(img, "quiz_2.jpg"))

    img, draw = _new_canvas(PALETTE[2])
    draw_wrapped_text(draw, "CORRECT: " + content["options"][content["correct_index"]], get_font(54),
                       80, VIDEO_HEIGHT // 2 - 100, VIDEO_WIDTH - 160)
    if content.get("explanation"):
        draw_wrapped_text(draw, content["explanation"], get_font(36, bold=False),
                           80, VIDEO_HEIGHT // 2 + 220, VIDEO_WIDTH - 160)
    frames.append(_save(img, "quiz_3.jpg"))

    return frames


# --------------------------------------------------------------------- #
# Would you rather: intro -> split-screen options -> CTA
# --------------------------------------------------------------------- #
def render_wyr_frames(content):
    frames = []

    img, draw = _new_canvas(PALETTE[3])
    draw_wrapped_text(draw, "WOULD YOU RATHER...?", get_font(58), 80, VIDEO_HEIGHT // 2, VIDEO_WIDTH - 160)
    frames.append(_save(img, "wyr_1.jpg"))

    half = VIDEO_HEIGHT // 2
    img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), color=PALETTE[4])
    top = Image.new("RGB", (VIDEO_WIDTH, half), color=PALETTE[4])
    bottom = Image.new("RGB", (VIDEO_WIDTH, half), color=PALETTE[5])
    img.paste(top, (0, 0))
    img.paste(bottom, (0, half))
    draw = ImageDraw.Draw(img, "RGBA")
    decorative_circles(draw, VIDEO_WIDTH, half, count=2)
    draw_wrapped_text(draw, content["option_a"], get_font(48), 80, half // 2, VIDEO_WIDTH - 160)
    draw.rectangle([0, half - 4, VIDEO_WIDTH, half + 4], fill=(255, 255, 255))
    draw_wrapped_text(draw, "OR", get_font(38), 0, half, VIDEO_WIDTH, fill=(255, 230, 0), align_center=True)
    draw_wrapped_text(draw, content["option_b"], get_font(48), 80, half + half // 2, VIDEO_WIDTH - 160)
    frames.append(_save(img, "wyr_2.jpg"))

    img, draw = _new_canvas(PALETTE[6])
    draw_wrapped_text(draw, "COMMENT YOUR CHOICE!", get_font(50), 80, VIDEO_HEIGHT // 2, VIDEO_WIDTH - 160)
    frames.append(_save(img, "wyr_3.jpg"))

    return frames


# --------------------------------------------------------------------- #
# Ranking / Top-N: intro -> countdown frames
# --------------------------------------------------------------------- #
def render_ranking_frames(content):
    frames = []

    img, draw = _new_canvas(PALETTE[0])
    draw_wrapped_text(draw, content["title"], get_font(56), 80, VIDEO_HEIGHT // 2, VIDEO_WIDTH - 160)
    frames.append(_save(img, "rank_0.jpg"))

    items = content["items"]
    n = len(items)
    for i, item in enumerate(items):
        rank = n - i
        color = PALETTE[(i + 1) % len(PALETTE)]
        img, draw = _new_canvas(color)
        draw_wrapped_text(draw, f"#{rank}", get_font(160), 80, VIDEO_HEIGHT // 2 - 260, VIDEO_WIDTH - 160)
        draw_wrapped_text(draw, item, get_font(48), 80, VIDEO_HEIGHT // 2 + 180, VIDEO_WIDTH - 160)
        frames.append(_save(img, f"rank_{i + 1}.jpg"))

    return frames


# --------------------------------------------------------------------- #
# Text message story: progressively-revealed chat bubbles
# --------------------------------------------------------------------- #
def render_text_message_frames(content):
    frames = []
    messages = content["messages"]
    font_msg = get_font(38, bold=False)
    bubble_a = (0, 132, 255)
    bubble_b = (60, 60, 65)
    bg = (240, 240, 242)

    max_frames = min(len(messages), 6)
    for i in range(max_frames):
        visible = messages[max(0, i - 4):i + 1]  # keep last 5 bubbles on screen
        img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), color=bg)
        draw = ImageDraw.Draw(img)
        draw.rectangle([0, 0, VIDEO_WIDTH, 140], fill=(20, 20, 25))
        draw_wrapped_text(draw, "NEW MESSAGES", get_font(36), 40, 70, VIDEO_WIDTH - 80)

        y = 220
        for msg in visible:
            is_a = msg.get("sender", "A") == "A"
            color = bubble_a if is_a else bubble_b
            text = msg.get("text", "")
            lines = wrap_text(draw, text, font_msg, int(VIDEO_WIDTH * 0.62))
            line_h = int(font_msg.size * 1.3)
            bubble_h = line_h * len(lines) + 40
            bubble_w = max(
                (draw.textbbox((0, 0), line, font=font_msg)[2] for line in lines), default=100
            ) + 60
            bubble_w = min(bubble_w, int(VIDEO_WIDTH * 0.7))
            x = VIDEO_WIDTH - 60 - bubble_w if is_a else 60
            draw.rounded_rectangle([x, y, x + bubble_w, y + bubble_h], radius=28, fill=color)
            ty = y + 20
            for line in lines:
                draw.text((x + 24, ty), line, font=font_msg, fill=(255, 255, 255))
                ty += line_h
            y += bubble_h + 30

        frames.append(_save(img, f"msg_{i}.jpg"))

    return frames


# --------------------------------------------------------------------- #
# News style: breaking banner -> headline + body (optionally over a photo)
# --------------------------------------------------------------------- #
def render_news_frames(content, photo_path=None):
    frames = []

    img, draw = _new_canvas((178, 24, 24))
    draw.rectangle([0, 150, VIDEO_WIDTH, 230], fill=(255, 255, 255))
    draw_wrapped_text(draw, "BREAKING NEWS", get_font(44), 80, 190, VIDEO_WIDTH - 160,
                       fill=(178, 24, 24), shadow=None)
    draw_wrapped_text(draw, content["headline"], get_font(54), 80, VIDEO_HEIGHT // 2, VIDEO_WIDTH - 160)
    frames.append(_save(img, "news_1.jpg"))

    if photo_path and os.path.exists(photo_path):
        try:
            base = Image.open(photo_path).convert("RGBA").resize((VIDEO_WIDTH, VIDEO_HEIGHT))
            overlay = Image.new("RGBA", (VIDEO_WIDTH, VIDEO_HEIGHT), (0, 0, 0, 0))
            odraw = ImageDraw.Draw(overlay)
            odraw.rectangle([0, VIDEO_HEIGHT - 340, VIDEO_WIDTH, VIDEO_HEIGHT], fill=(0, 0, 0, 175))
            img = Image.alpha_composite(base, overlay).convert("RGB")
            draw = ImageDraw.Draw(img)
        except Exception as e:
            Logger.warning(f"Failed to composite news backdrop photo: {e}")
            img, draw = _new_canvas((30, 30, 40))
    else:
        img, draw = _new_canvas((30, 30, 40))

    draw.rectangle([0, 0, VIDEO_WIDTH, 110], fill=(178, 24, 24))
    draw_wrapped_text(draw, content["headline"], get_font(34), 40, 55, VIDEO_WIDTH - 80)
    draw_wrapped_text(draw, content["body"], get_font(40, bold=False), 80, VIDEO_HEIGHT - 260, VIDEO_WIDTH - 160)
    frames.append(_save(img, "news_2.jpg"))

    return frames


# --------------------------------------------------------------------- #
# Epic Quiz: dramatic intro -> (question -> countdown/reveal) x N rounds -> CTA
# Difficulty rises each round (green -> orange -> red) and rounds mix
# trivia + math, matching the round metadata from generate_epic_quiz_content.
# --------------------------------------------------------------------- #
DIFFICULTY_COLORS = {
    "easy": (39, 174, 96),
    "medium": (230, 126, 34),
    "hard": (192, 57, 43),
}

DIFFICULTY_LABELS = {
    "easy": {"ar": "سهل", "en": "EASY"},
    "medium": {"ar": "متوسط", "en": "MEDIUM"},
    "hard": {"ar": "صعب", "en": "HARD"},
}


def render_epic_quiz_frames(content, language="en"):
    frames = []

    # DejaVu Sans (the only font available for on-image text) has no color
    # emoji glyphs - they'd render as empty "tofu" boxes. Emoji are fine in
    # the YouTube title/description text, just not here.
    title_text = "THE ULTIMATE QUIZ CHALLENGE" if language != "ar" else "التحدي الأسطوري"

    # Dramatic title frame
    img, draw = _new_canvas((18, 18, 32))
    draw_wrapped_text(draw, title_text, get_font(58),
                       80, VIDEO_HEIGHT // 2 - 100, VIDEO_WIDTH - 160, fill=(255, 215, 0))
    rounds_label = "3 ROUNDS - DIFFICULTY RISING" if language != "ar" else "3 جولات - الصعوبة تتصاعد"
    draw_wrapped_text(draw, rounds_label, get_font(34, bold=False), 80,
                       VIDEO_HEIGHT // 2 + 140, VIDEO_WIDTH - 160)
    frames.append(_save(img, "epic_0.jpg"))

    for r in content["rounds"]:
        difficulty = r.get("difficulty", "medium")
        color = DIFFICULTY_COLORS.get(difficulty, PALETTE[0])
        label = DIFFICULTY_LABELS.get(difficulty, {}).get(
            language, DIFFICULTY_LABELS.get(difficulty, {}).get("en", difficulty.upper())
        )

        # Question frame
        img, draw = _new_canvas(color)
        draw_wrapped_text(draw, f"LEVEL {r['round_num']} - {label}", get_font(40), 80, 220, VIDEO_WIDTH - 160)
        draw_wrapped_text(draw, r["question"], get_font(52), 80, VIDEO_HEIGHT // 2 - 60, VIDEO_WIDTH - 160)
        if r["type"] == "trivia" and r.get("options"):
            labels = ["A", "B", "C", "D"]
            y = VIDEO_HEIGHT // 2 + 220
            for i, opt in enumerate(r["options"][:4]):
                draw_wrapped_text(draw, f"{labels[i]}. {opt}", get_font(36, bold=False),
                                   80, y, VIDEO_WIDTH - 160, align_center=False)
                y += 150
        frames.append(_save(img, f"epic_{r['round_num']}_q.jpg"))

        # Countdown / reveal frame
        countdown_text = "3... 2... 1..." if language != "ar" else "3... 2... 1..."
        reveal_color = tuple(min(c + 25, 255) for c in color)
        img, draw = _new_canvas(reveal_color)
        draw_wrapped_text(draw, countdown_text, get_font(40), 80, 240, VIDEO_WIDTH - 160)
        answer_label = "CORRECT:" if language != "ar" else "الإجابة الصحيحة:"
        draw_wrapped_text(draw, f"{answer_label} {r['correct_answer']}", get_font(50), 80, VIDEO_HEIGHT // 2, VIDEO_WIDTH - 160)
        if r.get("explanation"):
            draw_wrapped_text(draw, r["explanation"], get_font(32, bold=False),
                               80, VIDEO_HEIGHT // 2 + 220, VIDEO_WIDTH - 160)
        frames.append(_save(img, f"epic_{r['round_num']}_a.jpg"))

    # Outro / CTA
    img, draw = _new_canvas((18, 18, 32))
    outro = "HOW MANY DID YOU GET RIGHT?" if language != "ar" else "كم سؤال جاوبته صح؟"
    cta = "COMMENT YOUR SCORE" if language != "ar" else "اكتب نتيجتك في التعليقات"
    draw_wrapped_text(draw, outro, get_font(50), 80, VIDEO_HEIGHT // 2 - 80, VIDEO_WIDTH - 160, fill=(255, 215, 0))
    draw_wrapped_text(draw, cta, get_font(38, bold=False), 80, VIDEO_HEIGHT // 2 + 120, VIDEO_WIDTH - 160)
    frames.append(_save(img, "epic_outro.jpg"))

    return frames
