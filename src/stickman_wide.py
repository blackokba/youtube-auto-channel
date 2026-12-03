"""
stickman_wide.py - نسخة أفقية 16:9 من محرك الستيك مان (للفيديوهات الطويلة ~15 دقيقة).

تعيد استعمال الشخصيات والوضعيات والتأثيرات والأغراض من stickman_engine، وتضيف:
  - خلفيات أماكن بتصميم أفقي (ثابتة لتسريع التصيير)،
  - صور مولّدة بالذكاء الاصطناعي كخلفية ("bg_image_path") أو كلقطة كاملة بحركة كاميرا
    ("image_path" + "image_mode": "full")،
  - تصييرًا متوازيًا على عدة أنوية (كل مشهد مقطع مستقل ثم يُلصق)،
  - صورة مصغرة (thumbnail) للفيديو.

وصف المشهد نفسه كالنسخة العمودية، مع حقول إضافية اختيارية: bg_image_path, image_path, image_mode.
"""
import math
import multiprocessing as mp
import traceback
import os
import subprocess
import tempfile
from functools import lru_cache

from PIL import Image, ImageDraw

from src import stickman_engine as E
from src.logger import Logger
from src.stickman_engine import (ACC, BLUE, GREEN, GREY, PINK, YELLOW, Cv, POSES, PROPS, THEMES, _draw_icon,
                                 _camera, _effects, _hang, _mirror, draw_bubble, ease, stickman, wrap_text)

WW, WH = 1280, 720
G = 590                      # خط الأرض
WIDE_FPS = 15
TRANSITION = 0.3
SOLO_SC, DUO_SC = 0.88, 0.82


# ------------------------------------------------------------- خلفيات أفقية
def _cloud(cv, x, y, k):
    for dx, dy, r in ((-34, 8, 26), (0, 0, 34), (36, 8, 28), (8, 14, 26)):
        cv.circle((x + dx * k, y + dy * k), r * k, fill=(255, 255, 255))


def _stars(cv, n=90, ymax=420):
    for i in range(n):
        x, y = (i * 397 + i * i * 13 + 31) % WW, (i * 263 + i * i * 7 + 17) % ymax
        cv.circle((x, y), 1.6 + (i % 3) * 0.7, fill=(255, 255, 240))


def _bg_room(cv, sx):
    cv.rect((0, 0, WW, G), (238, 224, 204))
    cv.rect((0, G - 90, WW, G), (224, 206, 182))
    cv.rect((0, G - 94, WW, G - 86), (205, 185, 160))
    wood = (150, 120, 90)
    cv.rrect((130, 110, 350, 360), 10, fill=(190, 225, 250), outline=wood, w=10)
    cv.line((240, 110), (240, 360), 8, wood)
    cv.line((130, 235), (350, 235), 8, wood)
    cv.rrect((900, 130, 1060, 250), 6, fill=(250, 235, 200), outline=wood, w=8)
    cv.polygon([(912, 240), (960, 180), (990, 220), (1015, 196), (1050, 240)], fill=(120, 170, 120))
    cv.circle((1025, 160), 11, fill=YELLOW)


def _bg_outdoor(cv, sx):
    cv.grad(0, G, (120, 190, 245), (205, 238, 255))
    cv.circle((1090, 120), 92, fill=(255, 238, 150))
    cv.circle((1090, 120), 62, fill=(255, 220, 80))
    for cx, cy, k in ((220, 120, 1.0), (640, 210, 1.3), (960, 320, 0.8)):
        _cloud(cv, (cx - sx * 0.25) % (WW + 260) - 130, cy, k)
    for fac, base, col in ((0.3, 460, (140, 200, 130)), (0.55, 510, (110, 182, 100))):
        off = (sx * fac) % WW
        for o in (-off, -off + WW):
            cv.polygon([(o, G), (o, base + 40), (o + 260, base - 20), (o + 560, base + 45), (o + 860, base - 30),
                        (o + WW, base + 30), (o + WW, G)], fill=col)


def _bg_city(cv, sx):
    cv.grad(0, G, (170, 205, 240), (240, 228, 214))
    period = WW
    blds = ((0, 150, 330, (120, 135, 165)), (170, 110, 230, (146, 160, 188)), (300, 170, 380, (104, 118, 150)),
            (490, 120, 270, (138, 152, 182)), (630, 160, 340, (112, 126, 158)), (810, 120, 250, (150, 164, 192)),
            (950, 170, 390, (110, 124, 156)), (1140, 130, 290, (140, 154, 184)))
    off = (sx * 0.35) % period
    for base in (-off, -off + period):
        for x, w, h, col in blds:
            cv.rect((base + x, G - h, base + x + w, G), col)
            for wy in range(int(G - h + 22), G - 26, 42):
                for wx in range(int(x + 14), int(x + w - 20), 30):
                    lit = ((wx * 7 + wy * 3) // 10) % 3 != 0
                    cv.rect((base + wx, wy, base + wx + 14, wy + 20), (255, 232, 150) if lit else (90, 100, 130))
    dash = (sx * 1.2) % 160
    for i in range(-1, 10):
        cv.rect((i * 160 - dash, G + 70, i * 160 - dash + 90, G + 80), (240, 240, 240))


def _bg_lab(cv, sx):
    cv.rect((0, 0, WW, G), (226, 240, 238))
    cv.rect((0, G - 150, WW, G), (205, 226, 224))
    cv.rect((80, 250, 1200, 266), (160, 120, 80))
    cols = ((110, 200, 150), (240, 130, 120), (120, 160, 235), (245, 200, 90), (170, 130, 220))
    for i in range(8):
        x, col = 150 + i * 140, cols[i % 5]
        cv.polygon([(x - 12, 150), (x + 12, 150), (x + 12, 195), (x + 40, 250), (x - 40, 250), (x - 12, 195)],
                   fill=(236, 248, 250), outline=cv.ink, w=3)
        cv.polygon([(x - 26, 220), (x + 26, 220), (x + 40, 250), (x - 40, 250)], fill=col)
    cv.rrect((940, 300, 1150, 440), 10, fill=(255, 255, 255), outline=(150, 120, 90), w=6)
    cv.circle((1045, 370), 10, fill=BLUE)
    for a in (0, 60, 120):
        rad = math.radians(a)
        cv.circle((1045 + 44 * math.cos(rad), 370 + 20 * math.sin(rad)), 6, fill=ACC)


def _bg_classroom(cv, sx):
    cv.rect((0, 0, WW, G), (233, 223, 201))
    cv.rrect((130, 40, 1150, 420), 14, fill=(44, 86, 70), outline=(140, 100, 60), w=16)
    cv.rect((170, 428, 1110, 442), (160, 120, 80))
    cv.rrect((200, 434, 240, 446), 3, fill=(245, 245, 235))


def _bg_sunset(cv, sx):
    cv.grad(0, G, (255, 214, 150), (255, 140, 100))
    cv.circle((640, G - 20), 210, fill=(255, 232, 140))
    cv.circle((640, G - 20), 160, fill=(255, 205, 100))
    off = (sx * 0.3) % WW
    for o in (-off, -off + WW):
        cv.polygon([(o, G), (o, 480), (o + 320, 430), (o + 700, 490), (o + 1000, 440), (o + WW, 480), (o + WW, G)],
                   fill=(150, 90, 100))


def _bg_ocean(cv, sx):
    cv.grad(0, G, (110, 200, 240), (50, 130, 190))
    for i in range(14):
        cv.circle(((i * 211 + 90) % WW, (i * 97 + 60) % (G - 60)), 8 + (i % 3) * 5, outline=(235, 248, 255), w=3)
    for x in (90, 1190):
        for k in range(3):
            cv.line((x + k * 16, G), (x + k * 16 + 6, G - 140 + k * 20), 8, (60, 160, 100))


def _bg_space(cv, sx):
    cv.rect((0, 0, WW, G), (8, 10, 28))
    _stars(cv)
    cv.circle((1000, 190), 110, fill=(206, 122, 86))
    cv.circle((962, 160), 20, fill=(190, 104, 70))
    cv.polygon([(840, 230), (1180, 160), (1180, 184), (840, 254)], fill=(240, 210, 160))
    for x, rr in ((140, 46), (600, 30), (1050, 56)):
        cv.circle((x, G + 60), rr, fill=(58, 60, 82))


def _bg_evening(cv, sx):
    cv.grad(0, G, (12, 16, 44), (44, 56, 108))
    _stars(cv, 70, 360)
    cv.circle((1100, 130), 56, fill=(250, 244, 210))
    cv.circle((1082, 118), 52, fill=(12, 20, 50))
    off = (sx * 0.3) % WW
    for o in (-off, -off + WW):
        cv.polygon([(o, G), (o, 470), (o + 340, 420), (o + 720, 480), (o + WW, 440), (o + WW, G)], fill=(24, 40, 60))


BG = {"room": _bg_room, "outdoor": _bg_outdoor, "city": _bg_city, "lab": _bg_lab, "classroom": _bg_classroom,
      "sunset": _bg_sunset, "ocean": _bg_ocean, "space": _bg_space, "evening": _bg_evening}


@lru_cache(maxsize=48)
def _load_cover(path, size):
    """يحمّل صورة ويقصّها (cover) لتملأ الإطار بالكامل."""
    im = Image.open(path).convert("RGB")
    w, h = size
    k = max(w / im.width, h / im.height)
    nw, nh = int(im.width * k + 0.5), int(im.height * k + 0.5)
    im = im.resize((nw, nh), Image.LANCZOS)
    x0, y0 = (nw - w) // 2, (nh - h) // 2
    return im.crop((x0, y0, x0 + w, y0 + h))


def _draw_background(cv, spec, sx):
    bg_img = spec.get("bg_image_path")
    if bg_img and os.path.exists(bg_img):
        cv.im.paste(_load_cover(bg_img, cv.size))
        cv.rect((0, G + 6, WW, WH), tuple(int(c * 0.7) for c in cv.theme["ground"]) if cv.theme.get("scene") else
                cv.theme["ground"])
        return
    scene = cv.theme.get("scene")
    if scene:
        BG[scene](cv, sx)
        cv.rect((0, G, WW, WH), cv.theme["ground"])
        cv.rect((0, G, WW, G + 6), tuple(int(c * 0.75) for c in cv.theme["ground"]))
    else:
        cv.rect((0, G, WW, WH), cv.theme["ground"])
        cv.line((0, G + 3), (WW, G + 3), 4, cv.theme["ground"])


# ------------------------------------------------------------------- نصوص
@lru_cache(None)
def _chunks(text):
    chunks, cur = [], []
    for wd in text.split():
        trial = " ".join(cur + [wd])
        if cur and (len(trial) > 46 or len(cur) >= 9):
            chunks.append(cur)
            cur = [wd]
        else:
            cur.append(wd)
    if cur:
        chunks.append(cur)
    return tuple(tuple(c) for c in chunks)


def draw_caption(cv, text, t, d, size=40, y0=652):
    chunks = _chunks(text)
    n = sum(len(c) for c in chunks)
    if not n:
        return
    cur = min(n - 1, int(min(1.0, t / max(d * 0.82, 0.1)) * n))
    start = 0
    for chunk in chunks:
        if cur < start + len(chunk):
            break
        start += len(chunk)
    sz = size
    lines = [l.split() for l in wrap_text(cv, " ".join(chunk), sz, 1120)]
    space = cv.width(" ", sz)
    lh = sz * 1.25
    bw = max(sum(cv.width(w, sz) for w in l) + space * (len(l) - 1) for l in lines) + 60
    top = y0 - lh / 2 - 8
    cv.rrect((WW / 2 - bw / 2, top, WW / 2 + bw / 2, top + len(lines) * lh + 18), 24,
             fill=cv.theme["panel"], outline=cv.ink, w=4)
    idx = start
    for li, line in enumerate(lines):
        widths = [cv.width(w, sz) for w in line]
        x = WW / 2 - (sum(widths) + space * (len(line) - 1)) / 2
        for w, wd in zip(line, widths):
            cv.text((x, y0 + li * lh), w, sz, ACC if idx == cur else cv.ink, anchor="lm")
            x += wd + space
            idx += 1


def draw_title(cv, title, t, y=78):
    title = title.upper()
    lines = [p.strip() for p in title.split("|") if p.strip()][:2] if "|" in title else [title]
    size = 60
    while size > 34 and max(cv.width(l, size) for l in lines) > 1100:
        size -= 2
    pop = 0.7 + 0.3 * ease(t / 0.45)
    for i, l in enumerate(lines):
        cv.d.text((WW / 2 * cv.S, (y + i * size * 1.15) * cv.S), l, font=cv._f(size * pop),
                  fill=ACC if i == len(lines) - 1 else (255, 255, 255), anchor="mm",
                  stroke_width=max(1, int(5 * cv.S)), stroke_fill=(20, 20, 28))


# ------------------------------------------------------------------- المشهد
def draw_scene(cv, spec, t, d, idx=0, bg_cache=None):
    chars = spec.get("chars") or [{"pose": "idle"}]
    poses = [c.get("pose") for c in chars[:2]]
    full = spec.get("image_mode") == "full" and spec.get("image_path") and os.path.exists(spec["image_path"])
    prog = ease(t / max(d, 0.1))

    if full:                                        # لقطة صورة كاملة (Ken Burns)
        cv.im.paste(_load_cover(spec["image_path"], cv.size))
        sign = 1 if idx % 2 == 0 else -1
        _camera(cv, 1.02 + 0.10 * prog, WW / 2 + sign * 50 * (prog - 0.5), WH / 2)
        if spec.get("title"):
            draw_title(cv, spec["title"], t)
        draw_caption(cv, spec.get("narration", ""), t, d)
        return

    scroll = t * 70 if any(p in ("walk", "run") for p in poses) else 0
    if bg_cache is not None and not scroll:
        cv.im.paste(bg_cache)
    else:
        _draw_background(cv, spec, scroll)

    board = spec.get("board")
    if board and cv.theme.get("scene") == "classroom" and not spec.get("bg_image_path"):
        pop = ease(t / 0.4)
        for i, line in enumerate([l.strip() for l in board.split("|") if l.strip()][:2]):
            cv.text((WW / 2, 92 + i * 66), line.upper(), 50 * (0.8 + 0.2 * pop), (246, 246, 236))

    duo = len(chars) >= 2
    sc = DUO_SC if duo else SOLO_SC
    xs = (440, 840) if duo else (WW / 2,)
    props = list(spec.get("props") or [])[:2]
    slots = (150, 1130)
    for i, name in enumerate(props):
        fn = PROPS.get(name)
        if fn:
            fn(cv, slots[(i + len(name)) % 2] if len(props) == 1 else slots[i], G, t)

    heads = []
    for i, ch in enumerate(chars[:2]):
        face = ch.get("face", 1 if i == 0 else -1) if duo else ch.get("face", 1)
        p = POSES.get(ch.get("pose"), E._p_idle)(t, d)
        if face < 0:
            p = _mirror(p)
        kw = dict(arms=p.get("arms", _hang()), legs=p.get("legs", ((-8, -4), (8, 4))), lean=p.get("lean", 0),
                  mouth=ch.get("mouth") or p.get("mouth", "smile"), eyes=ch.get("eyes") or p.get("eyes", "dot"),
                  look=p.get("look", 0), bob=p.get("bob", 0), accessory=ch.get("accessory"), face=face,
                  brows=p.get("brows"), blink=((t + i * 1.3) % 3.4) < 0.12)
        x = xs[i] + p.get("dx", 0) * 2.4
        hc = stickman(cv, x, G, sc, **kw)
        _effects(cv, ch.get("pose"), hc, sc, t, face)
        heads.append((x, hc))

    bubble = spec.get("bubble")
    icons = [] if board else list(spec.get("icons") or [])[:3]
    if bubble:
        who = min(int(spec.get("bubble_who", 0)), len(heads) - 1)
        bx, hc = heads[who]
        draw_bubble(cv, bubble, bx, hc[1] - 52 * sc, spec.get("bubble_kind", "say"), t)
        icons = icons[:2]
    for i, name in enumerate(icons):
        sx_, sy_ = ((190, 400), (1090, 400), (190, 250))[i]
        _draw_icon(cv, name, sx_, sy_, 100, t, i)

    cam = spec.get("camera") or ("in", "out")[idx % 2]
    z = {"in": 1.0 + 0.06 * prog, "out": 1.06 - 0.06 * prog}.get(cam, 1.0)
    amp = 8 * max(0.0, 1 - t * 3) if any(p in ("shock", "angry") for p in poses) else 0.0
    _camera(cv, z, WW / 2, 380, amp * math.sin(t * 70), amp * math.cos(t * 63))

    if spec.get("title"):
        draw_title(cv, spec["title"], t)
    draw_caption(cv, spec.get("narration", ""), t, d)


# ---------------------------------------------------------------- التصيير
def _new_cv(spec, default_theme, scale, ssf):
    return Cv(spec.get("theme") or default_theme, scale, WW, WH, ssf)


def _frame(spec, t, d, idx, default_theme, scale, ssf, bg_cache=None):
    cv = _new_cv(spec, default_theme, scale, ssf)
    draw_scene(cv, spec, t, d, idx, bg_cache)
    return cv.finish()


def _safe_frame(spec, t, d, default_theme, scale, ssf):
    """إطار بديل بسيط (خلفية + تعليق) يُستعمل لو فشل رسم المشهد الكامل لأي سبب."""
    try:
        cv = _new_cv(spec, default_theme, scale, ssf)
        draw_caption(cv, spec.get("narration", ""), t, d)
        return cv.finish()
    except Exception:
        ow, oh = int(WW * scale), int(WH * scale)
        return Image.new("RGB", (ow, oh), (250, 247, 240))


def _make_bg_cache(spec, default_theme, scale, ssf):
    if spec.get("image_mode") == "full":
        return None
    cv = _new_cv(spec, default_theme, scale, ssf)
    _draw_background(cv, spec, 0)
    return cv.im.copy()


def _render_segment(job):
    """يصيّر مشهدًا واحدًا إلى مقطع mp4 (بلا صوت). يُنفَّذ في عملية مستقلة."""
    (i, spec, dur, prev_spec, prev_dur, seg_path, width, fps, ssf, default_theme) = job
    scale = width / WW
    ow, oh = int(WW * scale), int(WH * scale)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{ow}x{oh}",
           "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
           "-pix_fmt", "yuv420p", "-g", str(fps * 2), "-an", seg_path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    reported = False

    def report(where, exc):
        nonlocal reported
        if not reported:                       # نسجّل أول فشل لكل مشهد مع التفاصيل الكاملة (لتشخيصه لاحقًا)
            reported = True
            brief = {k: v for k, v in spec.items() if k != "narration"}
            Logger.error(f"Scene {i}: {where} failed ({type(exc).__name__}: {exc}) - using a simple fallback frame. "
                         f"spec={brief}\n{traceback.format_exc(limit=6)}")

    prev_img = None
    if prev_spec is not None:
        try:
            prev_img = _frame(prev_spec, max(0.0, prev_dur - 1.0 / fps), prev_dur, i - 1, default_theme, scale, ssf)
        except Exception as e:
            report("previous-frame", e)
            prev_img = _safe_frame(prev_spec, max(0.0, prev_dur - 1.0 / fps), prev_dur, default_theme, scale, ssf)
    try:
        bg_cache = _make_bg_cache(spec, default_theme, scale, ssf)
    except Exception as e:
        report("background", e)
        bg_cache = None
    n = max(1, round(dur * fps))
    try:
        for fi in range(n):
            t = fi / fps
            try:
                img = _frame(spec, t, dur, i, default_theme, scale, ssf, bg_cache)
            except Exception as e:
                report(f"frame t={t:.2f}", e)
                img = _safe_frame(spec, t, dur, default_theme, scale, ssf)
            if prev_img is not None and t < TRANSITION:
                p = ease(t / TRANSITION)
                frame = Image.new("RGB", (ow, oh))
                frame.paste(prev_img, (-int(p * ow), 0))
                frame.paste(img, (int((1 - p) * ow), 0))
                img = frame
            proc.stdin.write(img.tobytes())
    finally:
        try:
            proc.stdin.close()
        except Exception:
            pass
        proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"segment {i}: ffmpeg failed")
    return i, n


def quantize(seconds, fps=WIDE_FPS):
    return math.ceil(seconds * fps) / fps


def render_wide(scenes, durations, out_path, audio_path=None, width=1280, fps=WIDE_FPS, ssf=2,
                default_theme="light", workers=None, progress=None):
    """
    يصيّر الفيديو الأفقي. scenes/durations كما في النسخة العمودية.
    workers: عدد العمليات المتوازية (افتراضيًا عدد الأنوية بحد أقصى 4).
    """
    workers = workers or max(1, min(4, os.cpu_count() or 1))
    tmp = tempfile.mkdtemp(prefix="wide_")
    jobs = []
    for i, (spec, dur) in enumerate(zip(scenes, durations)):
        prev = (scenes[i - 1], durations[i - 1]) if i > 0 else (None, 0)
        jobs.append((i, spec, dur, prev[0], prev[1], os.path.join(tmp, f"seg_{i:04d}.mp4"), width, fps, ssf,
                     default_theme))

    total = 0
    if workers > 1:
        ctx = mp.get_context("fork")
        with ctx.Pool(workers) as pool:
            for k, (i, n) in enumerate(pool.imap(_render_segment, jobs, chunksize=1), 1):
                total += n
                if progress:
                    progress(k, len(jobs))
    else:
        for k, job in enumerate(jobs, 1):
            _, n = _render_segment(job)
            total += n
            if progress:
                progress(k, len(jobs))

    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w") as f:
        for job in jobs:
            f.write(f"file '{job[5]}'\n")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst]
    cmd += ["-i", audio_path] if audio_path else ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono"]
    cmd += ["-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest",
            "-movflags", "+faststart", out_path]
    subprocess.run(cmd, check=True, capture_output=True)
    for job in jobs:
        try:
            os.remove(job[5])
        except OSError:
            pass
    try:
        os.remove(lst)
        os.rmdir(tmp)
    except OSError:
        pass
    return total


def preview_frame(spec, t=1.5, d=6.0, theme="light", width=1280, idx=0):
    scale = width / WW
    return _frame(spec, t, d, idx, theme, scale, 2)


# ------------------------------------------------------------ صورة مصغرة
def make_thumbnail(title, out_path, theme="outdoor", bg_image_path=None, pose="shock", icon="exclaim"):
    """صورة مصغرة 1280x720: خلفية + شخصية متفاجئة + عنوان كبير بحواف سوداء."""
    cv = Cv(theme, 1.0, WW, WH, 2)
    spec = {"theme": theme}
    if bg_image_path:
        spec["bg_image_path"] = bg_image_path
    _draw_background(cv, spec, 0)
    p = POSES.get(pose, E._p_idle)(0.35, 3.0)
    stickman(cv, 1010, G + 20, 1.0, arms=p.get("arms", _hang()), mouth=p.get("mouth", "o"),
             eyes=p.get("eyes", "wide"), brows=p.get("brows"), accessory=None)
    _draw_icon(cv, icon, 860, 480, 150, 2.0, 0)
    words = title.upper().split()

    def layout(size):
        lines, cur = [], []
        for w in words:
            trial = " ".join(cur + [w])
            if cur and cv.width(trial, size) > 780:
                lines.append(" ".join(cur))
                cur = [w]
            else:
                cur.append(w)
        if cur:
            lines.append(" ".join(cur))
        return lines

    size = 130
    lines = layout(size)
    while (len(lines) > 3 or len(lines) * size * 1.12 > 560) and size > 60:
        size -= 6
        lines = layout(size)
    y0 = 360 - (len(lines) - 1) * size * 0.56
    for i, l in enumerate(lines):
        col = ACC if i == len(lines) - 1 else (255, 255, 255)
        cv.d.text((60 * cv.S, (y0 + i * size * 1.12) * cv.S), l, font=cv._f(size), fill=col, anchor="lm",
                  stroke_width=int(9 * cv.S), stroke_fill=(20, 20, 28))
    cv.finish().convert("RGB").save(out_path, "JPEG", quality=88)
    return out_path
