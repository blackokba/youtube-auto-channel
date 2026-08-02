"""
terminal_shorts_generator.py
=============================
يبني فيديو YouTube Shorts بأسلوب Terminal (شاشة سوداء + كتابة متحركة نيون):

  1. طول ثابت دائمًا = 60.0 ثانية بالضبط.
  2. مرحلة الكتابة (typing) متزامنة بالضبط مع مدة الصوت (narration).
  3. بعدها صندوق الكويز + عدّاد تنازلي 10 ثواني ثابتة (وقت تفكير).
  4. كشف الجواب الصحيح (تظليل أخضر) + وقفة.
  5. بطاقة Subscribe فآخر ثواني متبقية.
  6. الصوت: narration + صمت مُضاف تلقائيًا حتى يطابق الفيديو 60 ثانية بالضبط.
  7. ألوان عالية التباين (أخضر نيون / سيان / أصفر فاقع على خلفية شبه سوداء).
"""
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from src.config import Config
from src.logger import Logger

WIDTH = Config.VIDEO_WIDTH
HEIGHT = Config.VIDEO_HEIGHT
FPS = Config.VIDEO_FPS
TARGET_DURATION = Config.VIDEO_DURATION_SECONDS
THINKING_SECONDS = Config.THINKING_SECONDS
REVEAL_HOLD = 3.0
MIN_TYPING = 6.0

# ألوان عالية التباين والوضوح
BG_COLOR = (6, 8, 13)
TEXT_COLOR = (57, 255, 90)
PROMPT_COLOR = (255, 196, 0)
ACCENT_COLOR = (0, 224, 255)
CORRECT_BG = (20, 80, 40)
CORRECT_BORDER = (57, 255, 90)
WRONG_TEXT = (140, 145, 155)
WHITE = (245, 245, 245)

FONT_SIZE = 44
LINE_HEIGHT = 66
MARGIN_LEFT = 60
MARGIN_TOP = 260
CURSOR_BLINK_FRAMES = 15

FRAMES_DIR = Path("/tmp/yt_terminal_frames")


def get_font(size):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    ]
    for c in candidates:
        if Path(c).exists():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def wrap_line(line, max_chars=32):
    words = line.split(" ")
    wrapped, current = [], ""
    for w in words:
        test = f"{current} {w}".strip()
        if len(test) > max_chars:
            wrapped.append(current)
            current = w
        else:
            current = test
    if current:
        wrapped.append(current)
    return wrapped or [""]


def draw_logo(draw, font_small):
    badge_w, badge_h = 140, 64
    x, y = 40, 40
    draw.rounded_rectangle([x, y, x + badge_w, y + badge_h], radius=16,
                            outline=ACCENT_COLOR, width=4, fill=(16, 20, 28))
    text = "AI"
    bbox = draw.textbbox((0, 0), text, font=font_small)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((x + (badge_w - tw) / 2, y + (badge_h - th) / 2 - bbox[1]),
              text, font=font_small, fill=ACCENT_COLOR)


def draw_terminal_bar(draw):
    draw.rectangle([0, 140, WIDTH, 200], fill=(20, 24, 32))
    for i, color in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        draw.ellipse([50 + i * 42, 158, 74 + i * 42, 182], fill=color)


def base_frame(font_small):
    img = Image.new("RGB", (WIDTH, HEIGHT), BG_COLOR)
    draw = ImageDraw.Draw(img)
    draw_logo(draw, font_small)
    draw_terminal_bar(draw)
    return img, draw


def render_typing_frame(revealed_lines, partial_line, cursor_visible, font, font_small):
    img, draw = base_frame(font_small)
    y = MARGIN_TOP
    for line in revealed_lines:
        color = PROMPT_COLOR if line.startswith("$") else TEXT_COLOR
        draw.text((MARGIN_LEFT, y), line, font=font, fill=color)
        y += LINE_HEIGHT
    if partial_line:
        color = PROMPT_COLOR if partial_line.startswith("$") else TEXT_COLOR
        draw.text((MARGIN_LEFT, y), partial_line, font=font, fill=color)
        cx = MARGIN_LEFT + draw.textlength(partial_line, font=font)
        if cursor_visible:
            draw.rectangle([cx + 4, y, cx + 24, y + LINE_HEIGHT - 10], fill=TEXT_COLOR)
    return img


def draw_quiz_box(draw, font, font_small, quiz, countdown=None, answer_revealed=False):
    box_y = HEIGHT - 700
    draw.rounded_rectangle([50, box_y, WIDTH - 50, HEIGHT - 140], radius=28,
                            fill=(14, 17, 24), outline=ACCENT_COLOR, width=4)

    q_lines = wrap_line(f"❓ {quiz['quiz_question']}", 28)
    ty = box_y + 44
    for line in q_lines:
        draw.text((90, ty), line, font=font, fill=WHITE)
        ty += 58

    ty += 24
    labels = ["A)", "B)", "C)"]
    correct_idx = quiz.get("quiz_answer_index", 0)
    for i, opt in enumerate(quiz["quiz_options"]):
        if answer_revealed and i == correct_idx:
            draw.rounded_rectangle([70, ty - 8, WIDTH - 70, ty + 56], radius=12,
                                    fill=CORRECT_BG, outline=CORRECT_BORDER, width=3)
            color = CORRECT_BORDER
        elif answer_revealed:
            color = WRONG_TEXT
        else:
            color = TEXT_COLOR
        draw.text((90, ty), f"{labels[i]} {opt}", font=font_small, fill=color)
        ty += 76

    if countdown is not None:
        cd_text = str(max(1, countdown))
        cd_font = get_font(90)
        bbox = draw.textbbox((0, 0), cd_text, font=cd_font)
        tw = bbox[2] - bbox[0]
        draw.ellipse([WIDTH / 2 - 70, box_y - 170, WIDTH / 2 + 70, box_y - 30],
                     outline=PROMPT_COLOR, width=6, fill=(16, 20, 28))
        draw.text((WIDTH / 2 - tw / 2, box_y - 145), cd_text, font=cd_font, fill=PROMPT_COLOR)
    elif answer_revealed:
        label = "✅ Correct answer!"
        bbox = draw.textbbox((0, 0), label, font=font_small)
        tw = bbox[2] - bbox[0]
        draw.text((WIDTH / 2 - tw / 2, box_y - 90), label, font=font_small, fill=CORRECT_BORDER)


def render_static_with_quiz(all_lines, font, font_small, quiz, countdown=None, answer_revealed=False):
    img, draw = base_frame(font_small)
    y = MARGIN_TOP
    for line in all_lines:
        color = PROMPT_COLOR if line.startswith("$") else TEXT_COLOR
        draw.text((MARGIN_LEFT, y), line, font=font, fill=color)
        y += LINE_HEIGHT
    draw_quiz_box(draw, font, font_small, quiz, countdown=countdown, answer_revealed=answer_revealed)
    return img


def render_outro(font, font_small, sub_text="Follow for more! 🚀"):
    img, draw = base_frame(font_small)
    msg = "Subscribe 🔔"
    bbox = draw.textbbox((0, 0), msg, font=font)
    tw = bbox[2] - bbox[0]
    draw.text((WIDTH / 2 - tw / 2, HEIGHT / 2 - 60), msg, font=font, fill=ACCENT_COLOR)
    bbox2 = draw.textbbox((0, 0), sub_text, font=font_small)
    tw2 = bbox2[2] - bbox2[0]
    draw.text((WIDTH / 2 - tw2 / 2, HEIGHT / 2 + 30), sub_text, font=font_small, fill=TEXT_COLOR)
    return img


def _get_duration(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", path],
        capture_output=True, text=True, check=True,
    )
    return float(result.stdout.strip())


def build_terminal_short(script_data: dict, narration_audio_path: str, output_path: str):
    """
    script_data يحتاج: lines, quiz_question, quiz_options (3), quiz_answer_index
    narration_audio_path: ملف صوت (wav) جاهز من tts_engine.generate_audio()
    """
    narration_duration = _get_duration(narration_audio_path)

    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    for f in FRAMES_DIR.glob("*.png"):
        f.unlink()

    font = get_font(FONT_SIZE)
    font_small = get_font(32)

    all_lines = []
    for line in script_data["lines"]:
        all_lines.extend(wrap_line(line))

    joined = "".join(all_lines)
    total_chars = max(1, len(joined))

    typing_duration = max(MIN_TYPING, narration_duration)
    fixed_tail = THINKING_SECONDS + REVEAL_HOLD
    if typing_duration + fixed_tail > TARGET_DURATION:
        typing_duration = max(MIN_TYPING, TARGET_DURATION - fixed_tail)
        outro_hold = 0.0
    else:
        outro_hold = TARGET_DURATION - typing_duration - fixed_tail

    frame_idx = 0

    # ---- 1: كتابة متزامنة مع الصوت ----
    total_frames_typing = max(1, int(typing_duration * FPS))
    chars_per_frame = max(0.02, total_chars / total_frames_typing)

    line_boundaries, running = [], 0
    for line in all_lines:
        running += len(line)
        line_boundaries.append(running)

    revealed_chars = 0.0
    while revealed_chars < total_chars:
        revealed_chars = min(total_chars, revealed_chars + chars_per_frame)
        shown = joined[:int(revealed_chars)]
        lines_buffer, partial, prev_b = [], "", 0
        for i, boundary in enumerate(line_boundaries):
            if len(shown) >= boundary:
                lines_buffer.append(all_lines[i])
                prev_b = boundary
            else:
                partial = shown[prev_b:]
                break
        else:
            partial = ""
        cursor_visible = (frame_idx // CURSOR_BLINK_FRAMES) % 2 == 0
        img = render_typing_frame(lines_buffer, partial, cursor_visible, font, font_small)
        img.save(FRAMES_DIR / f"frame_{frame_idx:05d}.png")
        frame_idx += 1

    for _ in range(int(FPS * 0.5)):
        img = render_static_with_quiz(all_lines, font, font_small, script_data)
        img.save(FRAMES_DIR / f"frame_{frame_idx:05d}.png")
        frame_idx += 1

    # ---- 2: وقت التفكير الثابت 10 ثواني ----
    thinking_frames = int(THINKING_SECONDS * FPS)
    for i in range(thinking_frames):
        seconds_left = THINKING_SECONDS - (i / FPS)
        countdown = int(seconds_left) + 1
        img = render_static_with_quiz(all_lines, font, font_small, script_data, countdown=countdown)
        img.save(FRAMES_DIR / f"frame_{frame_idx:05d}.png")
        frame_idx += 1

    # ---- 3: كشف الجواب ----
    for _ in range(int(REVEAL_HOLD * FPS)):
        img = render_static_with_quiz(all_lines, font, font_small, script_data, answer_revealed=True)
        img.save(FRAMES_DIR / f"frame_{frame_idx:05d}.png")
        frame_idx += 1

    # ---- 4: outro ----
    for _ in range(int(outro_hold * FPS)):
        img = render_outro(font, font_small)
        img.save(FRAMES_DIR / f"frame_{frame_idx:05d}.png")
        frame_idx += 1

    # ---- الصوت: narration + صمت حتى 60 ثانية بالضبط ----
    padded_audio = str(Path(output_path).with_suffix("")) + "_padded.wav"
    subprocess.run([
        "ffmpeg", "-y", "-i", narration_audio_path,
        "-af", "apad", "-t", str(TARGET_DURATION),
        padded_audio,
    ], check=True, capture_output=True)

    subprocess.run([
        "ffmpeg", "-y",
        "-framerate", str(FPS),
        "-i", str(FRAMES_DIR / "frame_%05d.png"),
        "-i", padded_audio,
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-t", str(TARGET_DURATION),
        output_path,
    ], check=True, capture_output=True)

    Path(padded_audio).unlink(missing_ok=True)

    Logger.success(
        f"Terminal short built: {output_path} | {frame_idx} frames | "
        f"typing={typing_duration:.1f}s thinking={THINKING_SECONDS}s "
        f"reveal={REVEAL_HOLD}s outro={outro_hold:.1f}s"
    )
    return output_path
