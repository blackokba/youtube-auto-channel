"""
terminal_shorts_generator.py
=============================
يبني فيديو YouTube Shorts بأسلوب Terminal، بالبنية الجديدة:

  - 3 أسئلة، كل واحد بلوك مستقل مدته 20.0 ثانية بالضبط.
  - داخل كل بلوك: كتابة (typing) متزامنة مع صوت narration ديال هاد السؤال
    -> وقفة صغيرة -> عدّاد تفكير (تكة صوتية كل ثانية بدل الصمت التام)
    -> كشف الجواب الصحيح (تظليل أخضر).
  - بطاقة Subscribe فالآخر: 5.0 ثواني، مع صوت جينغل قصير (بلا صمت تام).
  - المجموع الكلي = NUM_QUESTIONS * SECONDS_PER_QUESTION + OUTRO_SECONDS (65s افتراضيًا).
  - الصوت حاضر طول الفيديو بالكامل: narration أثناء الكتابة، تكة (tick) أثناء
    التفكير، جينغل أثناء الـ outro — بلا أي فراغ صامت تام.
  - ألوان عالية التباين (أخضر نيون / سيان / أصفر فاقع على خلفية شبه سوداء).
"""
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from src.config import Config
from src.logger import Logger

WIDTH = Config.VIDEO_WIDTH
HEIGHT = Config.VIDEO_HEIGHT
FPS = Config.VIDEO_FPS
SECONDS_PER_QUESTION = Config.SECONDS_PER_QUESTION
OUTRO_SECONDS = Config.OUTRO_SECONDS
TOTAL_DURATION = Config.VIDEO_DURATION_SECONDS

REVEAL_HOLD = 2.0
BLOCK_TRANSITION_HOLD = 0.5
MIN_THINKING = 3.0
MIN_TYPING = 4.0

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
AUDIO_SR = 22050


# ==================== أدوات رسم ====================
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


def draw_logo(draw, font_small, question_num=None, total=None):
    badge_w, badge_h = 140, 64
    x, y = 40, 40
    draw.rounded_rectangle([x, y, x + badge_w, y + badge_h], radius=16,
                            outline=ACCENT_COLOR, width=4, fill=(16, 20, 28))
    text = "AI"
    bbox = draw.textbbox((0, 0), text, font=font_small)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((x + (badge_w - tw) / 2, y + (badge_h - th) / 2 - bbox[1]),
              text, font=font_small, fill=ACCENT_COLOR)

    if question_num is not None:
        qtext = f"{question_num}/{total}"
        bbox2 = draw.textbbox((0, 0), qtext, font=font_small)
        tw2 = bbox2[2] - bbox2[0]
        draw.rounded_rectangle(
            [WIDTH - 40 - tw2 - 40, 40, WIDTH - 40, 40 + badge_h], radius=16,
            outline=PROMPT_COLOR, width=4, fill=(16, 20, 28)
        )
        draw.text((WIDTH - 40 - tw2 - 20, y + (badge_h - th) / 2 - bbox[1]),
                  qtext, font=font_small, fill=PROMPT_COLOR)


def draw_terminal_bar(draw):
    draw.rectangle([0, 140, WIDTH, 200], fill=(20, 24, 32))
    for i, color in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        draw.ellipse([50 + i * 42, 158, 74 + i * 42, 182], fill=color)


def base_frame(font_small, question_num=None, total=None, bg=None):
    if bg is not None:
        img = bg.copy()
    else:
        img = Image.new("RGB", (WIDTH, HEIGHT), BG_COLOR)
    draw = ImageDraw.Draw(img)
    draw_logo(draw, font_small, question_num, total)
    draw_terminal_bar(draw)
    return img, draw


def prepare_background(image_path):
    """
    يحوّل صورة Pexels لخلفية مناسبة: تغطية كاملة للفريم (cover) + تمويه
    (blur) + تعتيم (dark overlay) باش يبقى النص فوقها واضح ومقروء.
    يرجّع PIL.Image جاهزة أو None عند الفشل.
    """
    try:
        from PIL import ImageFilter, ImageEnhance

        img = Image.open(image_path).convert("RGB")

        src_ratio = img.width / img.height
        target_ratio = WIDTH / HEIGHT
        if src_ratio > target_ratio:
            new_height = HEIGHT
            new_width = int(new_height * src_ratio)
        else:
            new_width = WIDTH
            new_height = int(new_width / src_ratio)
        img = img.resize((new_width, new_height), Image.LANCZOS)

        left = (new_width - WIDTH) // 2
        top = (new_height - HEIGHT) // 2
        img = img.crop((left, top, left + WIDTH, top + HEIGHT))

        img = img.filter(ImageFilter.GaussianBlur(radius=12))
        img = ImageEnhance.Brightness(img).enhance(0.55)

        overlay = Image.new("RGB", (WIDTH, HEIGHT), BG_COLOR)
        img = Image.blend(img, overlay, alpha=0.30)

        return img
    except Exception as e:
        Logger.warning(f"Background preparation failed: {e}")
        return None


def render_typing_frame(revealed_lines, partial_line, cursor_visible, font, font_small, qnum, total, bg=None):
    img, draw = base_frame(font_small, qnum, total, bg=bg)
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


def render_static_with_quiz(all_lines, font, font_small, quiz, qnum, total, countdown=None, answer_revealed=False, bg=None):
    img, draw = base_frame(font_small, qnum, total, bg=bg)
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


# ==================== أدوات صوت ====================
def _get_duration(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", path],
        capture_output=True, text=True, check=True,
    )
    return float(result.stdout.strip())


def _standardize_to_duration(input_path, output_path, duration):
    """يعيد ترميز أي ملف صوت لمدة محددة بالضبط (يضيف صمت إذا قصير، يقص إذا طويل)،
    بصيغة موحدة (mono 22050) باش يمكن دمجه مع مقاطع أخرى."""
    subprocess.run([
        "ffmpeg", "-y", "-i", input_path,
        "-ar", str(AUDIO_SR), "-ac", "1",
        "-af", f"apad,atrim=0:{duration}",
        output_path,
    ], check=True, capture_output=True)


def _generate_thinking_audio(duration, output_path):
    """
    موسيقى خفيفة أثناء وقفة التفكير: أكورد هادئ (3 نغمات C-E-G) مستمر
    بصوت خافت + نبضة تكة خفيفة فوقه لإعطاء إحساس العدّاد — بدل الصمت
    أو صوت التكة الجاف وحده.
    """
    if duration <= 0:
        duration = 0.05

    pad = "/tmp/_thinking_pad.wav"
    tick = "/tmp/_thinking_tick.wav"

    # أكورد هادئ: 3 نغمات (دو-مي-صول) ممزوجة بصوت خافت جدًا مع تحسّس بطيء
    subprocess.run([
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", f"sine=frequency=261.63:duration={duration}:sample_rate={AUDIO_SR}",
        "-f", "lavfi", "-i", f"sine=frequency=329.63:duration={duration}:sample_rate={AUDIO_SR}",
        "-f", "lavfi", "-i", f"sine=frequency=392.00:duration={duration}:sample_rate={AUDIO_SR}",
        "-filter_complex", "[0:a][1:a][2:a]amix=inputs=3:duration=longest,"
                            "tremolo=f=0.4:d=0.35,volume=0.13",
        "-ac", "1", pad,
    ], check=True, capture_output=True)

    # نبضة تكة خفيفة (إحساس العدّاد التنازلي) فوق الأكورد
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi",
        "-i", f"sine=frequency=880:duration={duration}:sample_rate={AUDIO_SR}",
        "-af", "tremolo=f=1:d=0.92,volume=0.16",
        "-ac", "1", tick,
    ], check=True, capture_output=True)

    subprocess.run([
        "ffmpeg", "-y", "-i", pad, "-i", tick,
        "-filter_complex", "[0:a][1:a]amix=inputs=2:duration=longest",
        "-ac", "1", output_path,
    ], check=True, capture_output=True)


def _generate_jingle_audio(duration, output_path):
    """جينغل لبطاقة الـ outro: نغمتين افتتاحيتين + نغمة خلفية خفيفة مستمرة
    تغطي باقي المدة بالكامل (بلا صمت تام حتى فآخر ثواني الفيديو)."""
    note1 = "/tmp/_jingle_note1.wav"
    note2 = "/tmp/_jingle_note2.wav"
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi",
        "-i", f"sine=frequency=523:duration=0.35:sample_rate={AUDIO_SR}",
        "-af", "volume=0.4,afade=t=out:st=0.25:d=0.1",
        "-ac", "1", note1,
    ], check=True, capture_output=True)
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi",
        "-i", f"sine=frequency=659:duration=0.35:sample_rate={AUDIO_SR}",
        "-af", "volume=0.4,afade=t=out:st=0.25:d=0.1",
        "-ac", "1", note2,
    ], check=True, capture_output=True)

    remaining = max(0.1, duration - 0.7)
    sustain = "/tmp/_jingle_sustain.wav"
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi",
        "-i", f"sine=frequency=392:duration={remaining}:sample_rate={AUDIO_SR}",
        "-af", "tremolo=f=2.5:d=0.6,volume=0.22",
        "-ac", "1", sustain,
    ], check=True, capture_output=True)

    concat_list = "/tmp/_jingle_concat.txt"
    with open(concat_list, "w") as f:
        f.write(f"file '{note1}'\nfile '{note2}'\nfile '{sustain}'\n")

    raw_jingle = "/tmp/_jingle_raw.wav"
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_list,
        "-ar", str(AUDIO_SR), "-ac", "1", raw_jingle,
    ], check=True, capture_output=True)

    _standardize_to_duration(raw_jingle, output_path, duration)


def _concat_audio(paths, output_path):
    inputs = []
    for p in paths:
        inputs += ["-i", p]
    filter_inputs = "".join(f"[{i}:a]" for i in range(len(paths)))
    filter_complex = f"{filter_inputs}concat=n={len(paths)}:v=0:a=1[out]"
    subprocess.run([
        "ffmpeg", "-y", *inputs,
        "-filter_complex", filter_complex,
        "-map", "[out]",
        output_path,
    ], check=True, capture_output=True)


# ==================== البناء الرئيسي ====================
def build_terminal_short(questions: list, output_path: str):
    """
    questions: قائمة (بطول NUM_QUESTIONS) من dict، كل واحد يحتوي:
        lines (list[str]), quiz_question, quiz_options (3), quiz_answer_index,
        narration_audio_path (ملف صوت جاهز من tts_engine.generate_audio)
    """
    n_questions = len(questions)
    total_target = n_questions * SECONDS_PER_QUESTION + OUTRO_SECONDS

    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    for f in FRAMES_DIR.glob("*.png"):
        f.unlink()

    font = get_font(FONT_SIZE)
    font_small = get_font(32)

    frame_idx = 0
    audio_pieces = []  # مسارات ملفات صوت جاهزة (بالترتيب الزمني)

    for qi, q in enumerate(questions, start=1):
        narration_path = q["narration_audio_path"]
        narration_duration = _get_duration(narration_path)

        bg_img = None
        bg_path = q.get("background_image_path")
        if bg_path:
            bg_img = prepare_background(bg_path)

        all_lines = []
        for line in q["lines"]:
            all_lines.extend(wrap_line(line))
        joined = "".join(all_lines)
        total_chars = max(1, len(joined))

        # ---- توزيع 20 ثانية: كتابة + وقفة + تفكير + كشف ----
        max_typing = SECONDS_PER_QUESTION - REVEAL_HOLD - MIN_THINKING - BLOCK_TRANSITION_HOLD
        typing_duration = max(MIN_TYPING, min(narration_duration, max_typing))
        thinking_duration = SECONDS_PER_QUESTION - typing_duration - REVEAL_HOLD - BLOCK_TRANSITION_HOLD
        thinking_duration = max(MIN_THINKING, thinking_duration)

        # ---- فريمات الكتابة ----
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
            img = render_typing_frame(lines_buffer, partial, cursor_visible, font, font_small, qi, n_questions, bg=bg_img)
            img.save(FRAMES_DIR / f"frame_{frame_idx:05d}.png")
            frame_idx += 1

        for _ in range(int(FPS * BLOCK_TRANSITION_HOLD)):
            img = render_static_with_quiz(all_lines, font, font_small, q, qi, n_questions, bg=bg_img)
            img.save(FRAMES_DIR / f"frame_{frame_idx:05d}.png")
            frame_idx += 1

        # ---- فريمات التفكير (عدّاد تنازلي) ----
        thinking_frames = int(thinking_duration * FPS)
        for i in range(thinking_frames):
            seconds_left = thinking_duration - (i / FPS)
            countdown = int(seconds_left) + 1
            img = render_static_with_quiz(all_lines, font, font_small, q, qi, n_questions, countdown=countdown, bg=bg_img)
            img.save(FRAMES_DIR / f"frame_{frame_idx:05d}.png")
            frame_idx += 1

        # ---- فريمات كشف الجواب ----
        for _ in range(int(REVEAL_HOLD * FPS)):
            img = render_static_with_quiz(all_lines, font, font_small, q, qi, n_questions, answer_revealed=True, bg=bg_img)
            img.save(FRAMES_DIR / f"frame_{frame_idx:05d}.png")
            frame_idx += 1

        # ---- صوت هاد البلوك: narration (مقصوص/مكمّل لمدة الكتابة) + تكة تفكير+كشف ----
        block_narration = f"/tmp/_block_{qi}_narration.wav"
        _standardize_to_duration(narration_path, block_narration, typing_duration + BLOCK_TRANSITION_HOLD)

        tick_duration = thinking_duration + REVEAL_HOLD
        block_tick = f"/tmp/_block_{qi}_tick.wav"
        _generate_thinking_audio(tick_duration, block_tick)

        audio_pieces.append(block_narration)
        audio_pieces.append(block_tick)

    # ---- outro: 5 ثواني + جينغل ----
    outro_frames = int(OUTRO_SECONDS * FPS)
    for _ in range(outro_frames):
        img = render_outro(font, font_small)
        img.save(FRAMES_DIR / f"frame_{frame_idx:05d}.png")
        frame_idx += 1

    outro_jingle = "/tmp/_outro_jingle.wav"
    _generate_jingle_audio(OUTRO_SECONDS, outro_jingle)
    audio_pieces.append(outro_jingle)

    # ---- تجميع الصوت الكامل (بلا أي فراغ صامت تام) ----
    combined_audio = "/tmp/_combined_audio.wav"
    _concat_audio(audio_pieces, combined_audio)

    final_audio = "/tmp/_final_audio.wav"
    _standardize_to_duration(combined_audio, final_audio, total_target)

    # ---- تجميع الفيديو النهائي ----
    subprocess.run([
        "ffmpeg", "-y",
        "-framerate", str(FPS),
        "-i", str(FRAMES_DIR / "frame_%05d.png"),
        "-i", final_audio,
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-t", str(total_target),
        output_path,
    ], check=True, capture_output=True)

    Logger.success(
        f"Terminal short built: {output_path} | {frame_idx} frames | "
        f"{n_questions} questions x {SECONDS_PER_QUESTION}s + {OUTRO_SECONDS}s outro "
        f"= {total_target}s total, audio continuous throughout"
    )
    return output_path
