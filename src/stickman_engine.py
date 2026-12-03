"""
stickman_engine.py - محرك رسوم ستيك مان مجاني (Pillow + FFmpeg فقط).

كل مشهد يُوصف ببيانات (dict) بدل كود، لذلك يستطيع الذكاء الاصطناعي كتابة
القصة كاملة:

    {
      "narration": "النص المنطوق (يظهر كتعليق نصي أيضًا)",
      "chars":   [{"pose": "laugh"}, {"pose": "tickle", "accessory": "glasses"}],
      "title":   "WHY CAN'T YOU|TICKLE YOURSELF?",    # اختياري ("|" = سطر جديد)
      "bubble":  "HA HA HA!",                          # اختياري
      "bubble_kind": "say" | "think", "bubble_who": 0, # اختياري
      "icons":   ["question", "star"],                 # اختياري (حتى 3)
      "theme":   "light" | "warm" | "mint" | "sky" | "night"   # اختياري
    }

الواجهة الرئيسية:  render(scenes, durations, out_path, audio_path=None, width=720)
"""
import math
import os
import subprocess
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

# ------------------------------------------------------------------ ثوابت
LW, LH = 720, 1280          # إحداثيات منطقية ثابتة (كل الرسم مبني عليها)
FPS = 24
GROUND = 920                # الأرض أعلى قليلًا لتجنب واجهة Shorts في أسفل الشاشة
SSF = 2                     # supersampling لحواف ناعمة

ACC = (230, 70, 50)
BLUE = (40, 110, 220)
GREEN = (40, 160, 90)
YELLOW = (250, 196, 40)
PINK = (240, 90, 130)
GREY = (150, 150, 150)

def _t(bg, ink, ground, panel, face=None, scene=None):
    return {"bg": bg, "ink": ink, "ground": ground, "panel": panel,
            "face": face or panel, "scene": scene}


THEMES = {
    # خلفيات سادة
    "light": _t((250, 247, 240), (25, 25, 30), (200, 195, 185), (255, 255, 255)),
    "warm":  _t((255, 238, 204), (40, 28, 20), (222, 196, 150), (255, 250, 238)),
    "mint":  _t((222, 244, 232), (20, 40, 35), (168, 205, 188), (246, 255, 250)),
    "sky":   _t((214, 235, 252), (18, 30, 50), (160, 190, 220), (244, 250, 255)),
    "night": _t((22, 24, 38), (240, 240, 245), (72, 74, 96), (40, 43, 64)),
    # أماكن (خلفيات مرسومة)
    "room":      _t((238, 224, 204), (30, 25, 25), (200, 156, 110), (255, 252, 245), (255, 255, 255), "room"),
    "outdoor":   _t((150, 205, 245), (25, 25, 30), (96, 170, 90), (255, 255, 255), (255, 255, 255), "outdoor"),
    "city":      _t((190, 215, 240), (25, 25, 32), (84, 88, 98), (255, 255, 255), (255, 255, 255), "city"),
    "lab":       _t((226, 240, 238), (20, 30, 35), (190, 205, 205), (255, 255, 255), (255, 255, 255), "lab"),
    "classroom": _t((233, 223, 201), (30, 25, 20), (184, 146, 104), (255, 252, 245), (255, 255, 255), "classroom"),
    "sunset":    _t((255, 190, 130), (50, 25, 25), (150, 92, 84), (255, 246, 235), (255, 252, 245), "sunset"),
    "ocean":     _t((110, 200, 240), (8, 28, 50), (226, 205, 150), (240, 250, 255), (255, 255, 255), "ocean"),
    "space":     _t((8, 10, 28), (240, 240, 250), (70, 72, 96), (40, 43, 64), (25, 28, 50), "space"),
    "evening":   _t((18, 24, 56), (240, 240, 250), (36, 56, 66), (40, 46, 86), (22, 26, 52), "evening"),
}

FONT_PATHS = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)


@lru_cache(None)
def _font(px):
    for p in FONT_PATHS:
        if os.path.exists(p):
            return ImageFont.truetype(p, max(1, int(px)))
    return ImageFont.load_default()


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def quantize(seconds):
    """يقرّب المدة لأعلى إلى عدد صحيح من الإطارات (للحفاظ على تزامن الصوت)."""
    return math.ceil(seconds * FPS) / FPS


# ------------------------------------------------------------------ canvas
class Cv:
    def __init__(self, theme="light", scale=1.0, lw=None, lh=None, ssf=None):
        self.theme = THEMES.get(theme, THEMES["light"])
        self.bg, self.ink = self.theme["bg"], self.theme["ink"]
        self.lw, self.lh = lw or LW, lh or LH          # الأبعاد المنطقية (عمودي افتراضيًا)
        self.S = scale * (ssf or SSF)
        self.size = (int(self.lw * self.S), int(self.lh * self.S))
        self.out = (int(self.lw * scale), int(self.lh * scale))
        self.im = Image.new("RGB", self.size, self.bg)
        self.d = ImageDraw.Draw(self.im)

    def _f(self, size):
        return _font(round(size * self.S))

    @staticmethod
    def _box(box):
        """يرتّب الإحداثيات (x0<=x1, y0<=y1) ويرجّع None لو فيها NaN، فلا يرمي Pillow ValueError."""
        x0, y0, x1, y1 = (float(v) for v in box)
        if any(v != v for v in (x0, y0, x1, y1)):
            return None
        return min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)

    def rect(self, box, fill):
        b = self._box(box)
        if b is None:
            return
        s = self.S
        self.d.rectangle([b[0] * s, b[1] * s, b[2] * s, b[3] * s], fill=fill)

    def grad(self, y0, y1, c0, c1, steps=14):
        for i in range(steps):
            k = i / max(1, steps - 1)
            col = tuple(int(c0[j] + (c1[j] - c0[j]) * k) for j in range(3))
            self.rect((0, y0 + (y1 - y0) * i / steps, self.lw, y0 + (y1 - y0) * (i + 1) / steps + 1), col)

    def circle(self, c, r, fill=None, outline=None, w=0):
        r = abs(r)
        if r != r or c[0] != c[0] or c[1] != c[1]:
            return
        s = self.S
        self.d.ellipse([(c[0] - r) * s, (c[1] - r) * s, (c[0] + r) * s, (c[1] + r) * s],
                       fill=fill, outline=outline,
                       width=max(1, int(w * s)) if outline else 0)

    def line(self, p, q, w=8, c=None):
        c = c or self.ink
        s = self.S
        self.d.line([p[0] * s, p[1] * s, q[0] * s, q[1] * s], fill=c, width=max(1, int(w * s)))
        self.circle(p, w / 2, fill=c)
        self.circle(q, w / 2, fill=c)

    def poly(self, pts, w=5, c=None):
        for a, b in zip(pts, pts[1:]):
            self.line(a, b, w, c)

    def polygon(self, pts, fill=None, outline=None, w=4):
        s = self.S
        if fill is not None:
            self.d.polygon([(x * s, y * s) for x, y in pts], fill=fill)
        if outline is not None:
            self.poly(list(pts) + [pts[0]], w, outline)

    def rrect(self, box, r, fill=None, outline=None, w=0):
        b = self._box(box)
        if b is None:
            return
        s = self.S
        r = max(0.0, min(abs(r), (b[2] - b[0]) / 2, (b[3] - b[1]) / 2))   # نصف قطر لا يتجاوز نصف الصندوق
        self.d.rounded_rectangle([v * s for v in b], r * s, fill=fill, outline=outline,
                                 width=max(1, int(w * s)) if outline else 0)

    def text(self, xy, s, size, fill=None, anchor="mm"):
        self.d.text((xy[0] * self.S, xy[1] * self.S), s, font=self._f(size),
                    fill=fill or self.ink, anchor=anchor)

    def width(self, s, size):
        return self._f(size).getlength(s) / self.S

    def finish(self):
        return self.im.resize(self.out, Image.LANCZOS)

    def frame_bytes(self):
        return self.finish().tobytes()


# --------------------------------------------------------------- ستيك مان
def P(o, ang, length):
    """نقطة تبعد length عن o بزاوية ang (0 = لأسفل، 180 = لأعلى)."""
    a = math.radians(ang)
    return (o[0] + length * math.sin(a), o[1] + length * math.cos(a))


def stickman(cv, x, ground, sc=1.0, arms=((-15, -8), (15, 8)), legs=((-8, -4), (8, 4)),
             lean=0, mouth="smile", eyes="dot", look=0, bob=0, accessory=None, face=1, color=None,
             brows=None, blink=False):
    color = color or cv.ink
    hip = (x, ground - 197 * sc + bob)
    up = 180 + lean
    neck = P(hip, up, 150 * sc)
    sh = P(hip, up, 138 * sc)
    w = 10 * sc

    for a1, a2 in legs:
        knee = P(hip, a1, 100 * sc)
        foot = P(knee, a2, 100 * sc)
        cv.line(hip, knee, w, color)
        cv.line(knee, foot, w, color)
        cv.line(foot, (foot[0] + (18 if a1 >= 0 else -18) * sc, foot[1]), w, color)

    cv.line(hip, neck, w, color)

    for a1, a2 in arms:
        el = P(sh, a1, 85 * sc)
        hand = P(el, a2, 80 * sc)
        cv.line(sh, el, w, color)
        cv.line(el, hand, w, color)

    r = 52 * sc
    hc = P(neck, up, r)
    cv.circle(hc, r, fill=cv.theme.get("face", cv.bg), outline=color, w=w)

    # العيون
    ey = hc[1] - 8 * sc
    for s in (-1, 1):
        ex = hc[0] + s * 18 * sc + look * 6 * sc
        if brows:
            inner, outer = ex - s * 9 * sc, ex + s * 11 * sc
            if brows == "angry":
                yi, yo = ey - 9 * sc, ey - 22 * sc
            elif brows == "sad":
                yi, yo = ey - 22 * sc, ey - 11 * sc
            else:
                yi, yo = ey - 26 * sc, ey - 22 * sc
            cv.line((inner, yi), (outer, yo), 4 * sc, color)
        if blink and eyes == "dot":
            cv.line((ex - 7 * sc, ey), (ex + 7 * sc, ey), 4 * sc, color)
        elif eyes == "closed":
            cv.line((ex - 7 * sc, ey), (ex + 7 * sc, ey), 4 * sc, color)
        elif eyes == "wide":
            cv.circle((ex, ey), 10 * sc, fill=(255, 255, 255), outline=color, w=3 * sc)
            cv.circle((ex + look * 3 * sc, ey), 4 * sc, fill=(20, 20, 25))
        else:
            cv.circle((ex, ey), 5.5 * sc, fill=color)

    # الفم
    mx, my = hc[0] + look * 4 * sc, hc[1] + 22 * sc
    lw = 5 * sc
    if mouth == "smile":
        cv.poly([(mx + 22 * sc * math.cos(math.radians(a)), my - 8 * sc + 12 * sc * math.sin(math.radians(a)))
                 for a in range(20, 161, 10)], lw, color)
    elif mouth == "frown":
        cv.poly([(mx + 20 * sc * math.cos(math.radians(a)), my + 6 * sc - 11 * sc * math.sin(math.radians(a)))
                 for a in range(20, 161, 10)], lw, color)
    elif mouth == "flat":
        cv.line((mx - 15 * sc, my), (mx + 15 * sc, my), lw, color)
    elif mouth == "open":
        cv.circle((mx, my - 2 * sc), 14 * sc, fill=color)
        cv.circle((mx, my + 4 * sc), 7 * sc, fill=ACC)
    elif mouth == "o":
        cv.circle((mx, my), 9 * sc, outline=color, w=lw)

    _accessory(cv, accessory, hc, r, sc, face, color)
    return hc


def _accessory(cv, name, hc, r, sc, face, color):
    if not name:
        return
    if name == "glasses":
        for s in (-1, 1):
            cv.circle((hc[0] + s * 18 * sc, hc[1] - 8 * sc), 15 * sc, outline=color, w=3.5 * sc)
        cv.line((hc[0] - 4 * sc, hc[1] - 8 * sc), (hc[0] + 4 * sc, hc[1] - 8 * sc), 3.5 * sc, color)
    elif name == "hat":
        yb = hc[1] - r + 2 * sc
        cv.rrect((hc[0] - 30 * sc, yb - 40 * sc, hc[0] + 30 * sc, yb), 4 * sc, fill=color)
        cv.line((hc[0] - 50 * sc, yb), (hc[0] + 50 * sc, yb), 8 * sc, color)
        cv.line((hc[0] - 30 * sc, yb - 12 * sc), (hc[0] + 30 * sc, yb - 12 * sc), 6 * sc, ACC)
    elif name == "crown":
        yb = hc[1] - r + 4 * sc
        x = hc[0]
        pts = [(x - 30 * sc, yb), (x - 30 * sc, yb - 32 * sc), (x - 15 * sc, yb - 15 * sc),
               (x, yb - 36 * sc), (x + 15 * sc, yb - 15 * sc), (x + 30 * sc, yb - 32 * sc),
               (x + 30 * sc, yb)]
        cv.polygon(pts, fill=YELLOW, outline=color, w=3.5 * sc)
    elif name == "cap":
        R = r + 2 * sc
        pts = [(hc[0] + R * math.cos(math.radians(a)), hc[1] + R * math.sin(math.radians(a)))
               for a in range(200, 341, 10)]
        cv.polygon(pts, fill=ACC, outline=color, w=3.5 * sc)
        y = hc[1] - 18 * sc
        cv.line((hc[0] + face * 40 * sc, y), (hc[0] + face * 78 * sc, y + 4 * sc), 7 * sc, ACC)


# ------------------------------------------------------------------- الوضعيات
def _hang(sway=0):
    return ((-15 + sway, -8), (15 - sway, 8))


def _p_idle(t, d):
    s = math.sin(t * 2)
    return dict(arms=_hang(3 * s), bob=2 * s, mouth="smile")


def _p_talk(t, d):
    s = math.sin(t * 5)
    return dict(arms=((-20, -10), (35 + 10 * s, 20 + 15 * math.sin(t * 5 + 1))),
                mouth="open" if int(t * 6) % 2 else "smile", bob=2 * abs(math.sin(t * 3)))


def _p_shrug(t, d):
    w = 8 * math.sin(t * 5)
    return dict(arms=((-60 + w, -170 + w), (60 - w, 170 - w)), mouth="o", bob=3 * math.sin(t * 4))


def _p_think(t, d):
    return dict(arms=((-15, -8), (30, 170 + 4 * math.sin(t * 3))), mouth="flat", brows="up",
                lean=2 * math.sin(t * 1.5), bob=2 * math.sin(t * 2), look=0.6)


def _p_point(t, d):
    return dict(arms=((-15, -8), (100 + 4 * math.sin(t * 6), 100 + 4 * math.sin(t * 6))),
                mouth="smile", look=1, lean=-3)


def _p_wave(t, d):
    return dict(arms=((-15, -8), (150, 150 + 25 * math.sin(t * 10))), mouth="smile",
                bob=4 * abs(math.sin(t * 5)))


def _p_laugh(t, d):
    sh = math.sin(t * 28)
    return dict(arms=((-35 + 8 * sh, -20), (35 - 8 * sh, 20)), mouth="open", eyes="closed",
                lean=4 * sh, bob=5 * abs(math.sin(t * 14)))


def _p_shock(t, d):
    jump = -34 * max(0.0, 1 - t * 3) * abs(math.cos(t * 9))
    return dict(arms=((-125, -170), (125, 170)), mouth="o", eyes="wide", bob=jump, brows="up")


def _p_sad(t, d):
    return dict(arms=_hang(), mouth="frown", lean=5, bob=1.5 * math.sin(t * 2), eyes="dot", brows="sad")


def _p_celebrate(t, d):
    return dict(arms=((-150 + 10 * math.sin(t * 9), -155), (150 - 10 * math.sin(t * 9), 155)),
                mouth="open", bob=-16 * abs(math.sin(t * 7)))


def _p_walk(t, d):
    sw = 32 * math.sin(t * 8)
    return dict(arms=((-sw * 0.8, -sw * 0.8), (sw * 0.8, sw * 0.8)), legs=((sw, sw * 0.4), (-sw, -sw * 0.4)),
                mouth="smile", bob=3 * abs(math.sin(t * 8)), look=1,
                dx=-140 + 280 * (t / max(d, 0.1)))


def _p_run(t, d):
    sw = 48 * math.sin(t * 13)
    return dict(arms=((-sw * 0.9, -sw * 0.9 + 70), (sw * 0.9, sw * 0.9 + 70)), legs=((sw, sw * 0.9), (-sw, -sw * 0.9)),
                mouth="open", bob=6 * abs(math.sin(t * 13)), lean=-8, look=1,
                dx=-170 + 340 * (t / max(d, 0.1)))


def _p_tickle(t, d):
    wig = 25 * math.sin(t * 30)
    return dict(arms=((80, 95 + wig), (70, 100 + 25 * math.sin(t * 30 + 2))), mouth="smile", lean=-7)


def _p_tickle_self(t, d):
    return dict(arms=((-15, -8), (40, -65 + 12 * math.sin(t * 30))), mouth="flat")


def _p_cold(t, d):
    return dict(arms=((25, -95), (-25, 95)), mouth="frown", eyes="closed", brows="sad",
                lean=2.5 * math.sin(t * 40), bob=1.5 * math.sin(t * 37))


def _p_angry(t, d):
    s = math.sin(t * 22)
    return dict(arms=((-55 + 5 * s, -150), (55 - 5 * s, 150)), mouth="frown", eyes="wide", brows="angry",
                lean=3 * s, bob=1.5 * abs(s))


def _p_sleep(t, d):
    return dict(arms=_hang(), mouth="flat", eyes="closed", lean=9 + 2 * math.sin(t * 1.5),
                bob=2 * math.sin(t * 1.5))


POSES = {
    "idle": _p_idle, "talk": _p_talk, "shrug": _p_shrug, "think": _p_think, "point": _p_point,
    "wave": _p_wave, "laugh": _p_laugh, "shock": _p_shock, "sad": _p_sad, "celebrate": _p_celebrate,
    "walk": _p_walk, "run": _p_run, "tickle": _p_tickle, "tickle_self": _p_tickle_self,
    "cold": _p_cold, "angry": _p_angry, "sleep": _p_sleep,
}

MOUTHS = ("smile", "frown", "flat", "open", "o")
ACCESSORIES = ("glasses", "hat", "crown", "cap")


def _mirror(p):
    q = dict(p)
    q["arms"] = tuple((-a, -b) for a, b in p["arms"])
    if "legs" in p:
        q["legs"] = tuple((-a, -b) for a, b in p["legs"])
    for k in ("lean", "look", "dx"):
        if k in q:
            q[k] = -q[k]
    return q


# --------------------------------------------------------------------- مؤثرات
CONFETTI = (ACC, BLUE, YELLOW, GREEN, PINK)


def _effects(cv, pose, hc, sc, t, face):
    x, y = hc
    r = 52 * sc
    if pose == "shock":
        for k, sgn in enumerate((1, -1)):
            yy = y - r * 0.2 + ((t * 55 + k * 20) % 40)
            cv.circle((x + sgn * r * 1.05, yy), 6 * sc, fill=BLUE)
    elif pose == "angry":
        k = 1 + 0.25 * math.sin(t * 14)
        cx, cy = x + r * 0.95, y - r * 1.0
        for a in (45, 135, 225, 315):
            rad = math.radians(a)
            cv.line((cx + 7 * k * math.cos(rad), cy + 7 * k * math.sin(rad)),
                    (cx + 20 * k * math.cos(rad), cy + 20 * k * math.sin(rad)), 4 * sc, ACC)
    elif pose == "sad":
        for sgn in (-1, 1):
            cv.circle((x + sgn * 18 * sc, y - 2 * sc + (t * 70 + (10 if sgn > 0 else 0)) % 46), 5 * sc, fill=BLUE)
    elif pose == "celebrate":
        for i in range(16):
            px = x + ((i * 53) % 300 - 150)
            py = y - 210 + ((i * 37 + t * 170) % 430)
            cv.rrect((px - 5, py - 3, px + 5, py + 3), 2, fill=CONFETTI[i % 5])
    elif pose == "run":
        for i in range(3):
            yy = y + 80 + i * 55
            x1 = x - face * (70 + 10 * i)
            cv.line((x1, yy), (x1 - face * (60 + 20 * math.sin(t * 20 + i)), yy), 5, GREY)
    elif pose == "sleep":
        _icon_zzz(cv, x + r * 1.5, y - r * 0.6, 80, t)
    elif pose == "laugh":
        for sgn in (-1, 1):
            cv.circle((x + sgn * (r + 12 + 6 * math.sin(t * 20)), y - 4 * sc), 5 * sc, fill=BLUE)


# --------------------------------------------------------------------- أيقونات
def _icon_question(cv, x, y, s, t):
    cv.text((x, y), "?", s * 1.1, ACC)


def _icon_exclaim(cv, x, y, s, t):
    cv.text((x, y), "!", s * 1.1, ACC)


def _icon_bulb(cv, x, y, s, t):
    for i in range(5):
        a = math.radians(-150 + i * 30)
        L = s * (0.50 + 0.08 * math.sin(t * 8 + i))
        cv.line((x + s * 0.44 * math.cos(a), y - s * 0.08 + s * 0.44 * math.sin(a)),
                (x + L * math.cos(a) + s * 0.1 * math.cos(a), y - s * 0.08 + L * math.sin(a)), 4, YELLOW)
    cv.circle((x, y - s * 0.08), s * 0.34, fill=YELLOW, outline=cv.ink, w=4)
    cv.rrect((x - s * 0.15, y + s * 0.24, x + s * 0.15, y + s * 0.4), 4, fill=GREY, outline=cv.ink, w=3)


def _icon_heart(cv, x, y, s, t):
    k = s / 40.0 * (1 + 0.08 * math.sin(t * 8))
    pts = []
    for i in range(0, 361, 12):
        a = math.radians(i)
        hx = 16 * math.sin(a) ** 3
        hy = 13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)
        pts.append((x + hx * k * 1.0, y - hy * k * 1.0))
    cv.polygon(pts, fill=PINK, outline=cv.ink, w=3)


def _icon_clock(cv, x, y, s, t):
    r = s * 0.42
    cv.circle((x, y), r, fill=cv.theme["panel"], outline=cv.ink, w=5)
    a = math.radians(t * 90)
    cv.line((x, y), (x + r * 0.8 * math.sin(a), y - r * 0.8 * math.cos(a)), 4)
    a2 = a / 12
    cv.line((x, y), (x + r * 0.5 * math.sin(a2), y - r * 0.5 * math.cos(a2)), 6)


def _icon_money(cv, x, y, s, t):
    cv.circle((x, y), s * 0.4, fill=YELLOW, outline=cv.ink, w=4)
    cv.text((x, y + 2), "$", s * 0.55, (30, 30, 30))


def _icon_star(cv, x, y, s, t):
    R = s * 0.45
    rot = math.sin(t * 3) * 0.2
    pts = []
    for i in range(10):
        a = rot + math.radians(-90 + i * 36)
        rr = R if i % 2 == 0 else R * 0.45
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    cv.polygon(pts, fill=YELLOW, outline=cv.ink, w=3)


def _icon_check(cv, x, y, s, t):
    cv.circle((x, y), s * 0.42, fill=GREEN)
    cv.poly([(x - s * 0.2, y), (x - s * 0.05, y + s * 0.16), (x + s * 0.22, y - s * 0.15)], 8, (255, 255, 255))


def _icon_cross(cv, x, y, s, t):
    r = s * 0.38
    cv.line((x - r, y - r), (x + r, y + r), 11, ACC)
    cv.line((x - r, y + r), (x + r, y - r), 11, ACC)


def _icon_zzz(cv, x, y, s, t):
    for i, k in enumerate((0.5, 0.7, 0.95)):
        cv.text((x - s * 0.3 + i * s * 0.32, y + s * 0.3 - i * s * 0.32 - 6 * math.sin(t * 2 + i)),
                "Z", s * k * 0.6, BLUE)


def _icon_warning(cv, x, y, s, t):
    pts = [(x, y - s * 0.42), (x + s * 0.46, y + s * 0.36), (x - s * 0.46, y + s * 0.36)]
    cv.polygon(pts, fill=YELLOW, outline=cv.ink, w=5)
    cv.text((x, y + s * 0.12), "!", s * 0.5, (30, 30, 30))


def _icon_bolt(cv, x, y, s, t):
    k = s / 100.0
    pts = [(x + 10 * k, y - 45 * k), (x - 25 * k, y + 5 * k), (x - 2 * k, y + 5 * k),
           (x - 12 * k, y + 45 * k), (x + 27 * k, y - 8 * k), (x + 3 * k, y - 8 * k)]
    cv.polygon(pts, fill=YELLOW, outline=cv.ink, w=3)


def _icon_music(cv, x, y, s, t):
    cv.text((x, y), "\u266a", s * 1.1, BLUE)


def _icon_snow(cv, x, y, s, t):
    r = s * 0.4
    for a in (0, 60, 120):
        rad = math.radians(a + t * 20)
        cv.line((x - r * math.cos(rad), y - r * math.sin(rad)), (x + r * math.cos(rad), y + r * math.sin(rad)), 5, BLUE)


ICONS = {
    "question": _icon_question, "exclaim": _icon_exclaim, "bulb": _icon_bulb, "heart": _icon_heart,
    "clock": _icon_clock, "money": _icon_money, "star": _icon_star, "check": _icon_check,
    "cross": _icon_cross, "zzz": _icon_zzz, "warning": _icon_warning, "bolt": _icon_bolt,
    "music": _icon_music, "snow": _icon_snow,
}

# ------------------------------------------------------------------ نصوص
def wrap_text(cv, text, size, maxw):
    words, lines, cur = text.split(), [], []
    for wd in words:
        trial = " ".join(cur + [wd])
        if cur and cv.width(trial, size) > maxw:
            lines.append(" ".join(cur))
            cur = [wd]
        else:
            cur.append(wd)
    if cur:
        lines.append(" ".join(cur))
    return lines


def draw_title(cv, title, t):
    title = title.upper()
    if "|" in title:
        lines = [p.strip() for p in title.split("|") if p.strip()][:2]
    elif len(title) > 16 and " " in title:
        words = title.split()
        best, bi = 10 ** 9, 1
        for i in range(1, len(words)):
            diff = abs(len(" ".join(words[:i])) - len(" ".join(words[i:])))
            if diff < best:
                best, bi = diff, i
        lines = [" ".join(words[:bi]), " ".join(words[bi:])]
    else:
        lines = [title]
    size = 54
    while size > 28 and max(cv.width(l, size) for l in lines) > 650:
        size -= 2
    pop = 0.7 + 0.3 * ease(t / 0.45)
    ys = (205,) if len(lines) == 1 else (170, 170 + size * 1.4)
    for i, (l, y) in enumerate(zip(lines, ys)):
        col = ACC if (i == len(lines) - 1) else cv.ink
        cv.text((LW / 2, y), l, size * pop, col)


def draw_bubble(cv, text, cx, head_top, kind, t):
    size = 40
    lines = wrap_text(cv, text.upper(), size, 440)
    wmax = max(cv.width(l, size) for l in lines)
    pop = 0.85 + 0.15 * ease(t / 0.3)
    w, h = (wmax + 56) * pop, (len(lines) * size * 1.25 + 34) * pop
    x0 = min(max(cx - w / 2, 28), cv.lw - 28 - w)
    y1 = head_top - 46
    y0 = y1 - h
    panel = cv.theme["panel"]
    cv.rrect((x0, y0, x0 + w, y1), 28, fill=panel, outline=cv.ink, w=5)
    if kind == "think":
        cv.circle((cx, y1 + 18), 11, fill=panel, outline=cv.ink, w=4)
        cv.circle((cx - 6, y1 + 42), 6, fill=panel, outline=cv.ink, w=3)
    else:
        tx = min(max(cx, x0 + 40), x0 + w - 40)
        cv.polygon([(tx - 16, y1 - 2), (tx + 16, y1 - 2), (cx, y1 + 36)], fill=panel)
        cv.line((tx - 16, y1 - 1), (cx, y1 + 36), 5)
        cv.line((tx + 16, y1 - 1), (cx, y1 + 36), 5)
        cv.line((tx - 14, y1 - 1), (tx + 14, y1 - 1), 8, panel)
    for i, l in enumerate(lines):
        cv.text((x0 + w / 2, y0 + 17 * pop + (i + 0.5) * size * 1.25 * pop), l, size * pop)


@lru_cache(None)
def _caption_chunks(text):
    """يقسم التعليق لمقاطع قصيرة (<= 6 كلمات و 30 حرفًا) لتبقى في سطرين كحد أقصى."""
    chunks, cur = [], []
    for wd in text.split():
        trial = " ".join(cur + [wd])
        if cur and (len(trial) > 30 or len(cur) >= 6):
            chunks.append(cur)
            cur = [wd]
        else:
            cur.append(wd)
    if cur:
        chunks.append(cur)
    return tuple(tuple(c) for c in chunks)


def draw_caption(cv, text, t, d, size=50, y0=1000):
    """تعليق بأسلوب karaoke: مقطع قصير في كل مرة، والكلمة الحالية بلون مميز."""
    chunks = _caption_chunks(text)
    n = sum(len(c) for c in chunks)
    if not n:
        return
    cur_word = min(n - 1, int(min(1.0, t / max(d * 0.82, 0.1)) * n))
    start = 0
    for chunk in chunks:
        if cur_word < start + len(chunk):
            break
        start += len(chunk)

    sz = size
    lines = [l.split() for l in wrap_text(cv, " ".join(chunk), sz, 640)]
    while len(lines) > 2 and sz > 36:
        sz -= 2
        lines = [l.split() for l in wrap_text(cv, " ".join(chunk), sz, 640)]

    space = cv.width(" ", sz)
    lh, idx = sz * 1.25, start
    if cv.theme.get("scene"):      # لوحة خلفية تضمن وضوح النص فوق أي مشهد
        bw = max(sum(cv.width(wd, sz) for wd in l) + space * (len(l) - 1) for l in lines) + 56
        bh = len(lines) * lh + 22
        cv.rrect((LW / 2 - bw / 2, y0 - lh / 2 - 8, LW / 2 + bw / 2, y0 - lh / 2 - 8 + bh), 26,
                 fill=cv.theme["panel"], outline=cv.ink, w=4)
    for li, line in enumerate(lines):
        widths = [cv.width(wd, sz) for wd in line]
        x = LW / 2 - (sum(widths) + space * (len(line) - 1)) / 2
        for wd, wdt in zip(line, widths):
            cv.text((x, y0 + li * lh), wd, sz, ACC if idx == cur_word else cv.ink, anchor="lm")
            x += wdt + space
            idx += 1


# -------------------------------------------------------------- خلفيات الأماكن
def _lerp(c0, c1, k):
    return tuple(int(c0[i] + (c1[i] - c0[i]) * k) for i in range(3))


def _cloud(cv, x, y, k):
    for dx, dy, r in ((-34, 8, 26), (0, 0, 34), (36, 8, 28), (8, 14, 26)):
        cv.circle((x + dx * k, y + dy * k), r * k, fill=(255, 255, 255))


def _stars(cv, t, n=60, ymax=760):
    for i in range(n):
        x, y = (i * 127 + 31) % LW, (i * 211 + 17) % ymax
        r = 1.6 + (i % 3) * 0.7
        cv.circle((x, y), r * (0.8 + 0.2 * math.sin(t * 3 + i)), fill=(255, 255, 240))


def _bg_room(cv, t, sx):
    cv.rect((0, 0, LW, GROUND), (238, 224, 204))
    cv.rect((0, GROUND - 130, LW, GROUND), (224, 206, 182))
    cv.rect((0, GROUND - 134, LW, GROUND - 126), (205, 185, 160))
    wood = (150, 120, 90)
    cv.rrect((110, 300, 330, 560), 10, fill=(190, 225, 250), outline=wood, w=10)
    cv.line((220, 300), (220, 560), 8, wood)
    cv.line((110, 430), (330, 430), 8, wood)
    cv.rrect((470, 330, 610, 450), 6, fill=(250, 235, 200), outline=wood, w=8)
    cv.polygon([(482, 438), (525, 382), (555, 420), (580, 398), (598, 438)], fill=(120, 170, 120))
    cv.circle((578, 366), 11, fill=YELLOW)


def _bg_outdoor(cv, t, sx):
    cv.grad(0, GROUND, (120, 190, 245), (205, 238, 255))
    cv.circle((590, 190), 92, fill=(255, 238, 150))
    cv.circle((590, 190), 62, fill=(255, 220, 80))
    for cx, cy, k in ((140, 170, 1.0), (430, 280, 1.3), (660, 430, 0.8)):
        x = (cx - sx * 0.25 + t * 6) % (LW + 260) - 130
        _cloud(cv, x, cy, k)
    off = (sx * 0.3) % 720
    for o in (-off, -off + 720):
        cv.polygon([(o, GROUND), (o, 800), (o + 150, 740), (o + 320, 800), (o + 500, 730), (o + 720, 800),
                    (o + 720, GROUND)], fill=(140, 200, 130))
    off = (sx * 0.55) % 720
    for o in (-off, -off + 720):
        cv.polygon([(o, GROUND), (o, 868), (o + 220, 826), (o + 480, 872), (o + 720, 840), (o + 720, GROUND)],
                   fill=(110, 182, 100))


def _bg_city(cv, t, sx):
    cv.grad(0, GROUND, (170, 205, 240), (240, 228, 214))
    period = 760
    blds = ((0, 120, 520, (120, 135, 165)), (130, 90, 380, (146, 160, 188)), (230, 140, 640, (104, 118, 150)),
            (380, 100, 450, (138, 152, 182)), (490, 130, 580, (112, 126, 158)), (630, 120, 400, (150, 164, 192)))
    off = (sx * 0.35) % period
    for base in (-off, -off + period):
        for x, w, h, col in blds:
            cv.rect((base + x, GROUND - h, base + x + w, GROUND), col)
            for wy in range(int(GROUND - h + 24), GROUND - 30, 46):
                for wx in range(int(x + 14), int(x + w - 20), 30):
                    lit = ((wx * 7 + wy * 3) // 10) % 3 != 0
                    cv.rect((base + wx, wy, base + wx + 14, wy + 22), (255, 232, 150) if lit else (90, 100, 130))
    dash = (sx * 1.2) % 120
    for i in range(-1, 8):
        cv.rect((i * 120 - dash, GROUND + 78, i * 120 - dash + 70, GROUND + 88), (240, 240, 240))


def _bg_lab(cv, t, sx):
    cv.rect((0, 0, LW, GROUND), (226, 240, 238))
    cv.rect((0, GROUND - 200, LW, GROUND), (205, 226, 224))
    cv.rect((40, 440, 680, 458), (160, 120, 80))
    for i, col in enumerate(((110, 200, 150), (240, 130, 120), (120, 160, 235), (245, 200, 90), (170, 130, 220))):
        x = 100 + i * 125
        cv.polygon([(x - 12, 340), (x + 12, 340), (x + 12, 385), (x + 40, 440), (x - 40, 440), (x - 12, 385)],
                   fill=(236, 248, 250), outline=cv.ink, w=3)
        cv.polygon([(x - 26, 410), (x + 26, 410), (x + 40, 440), (x - 40, 440)], fill=col)
    cv.rrect((470, 150, 650, 300), 10, fill=(255, 255, 255), outline=(150, 120, 90), w=6)
    cv.circle((560, 225), 10, fill=BLUE)
    for a in (0, 60, 120):
        rad = math.radians(a + t * 25)
        cv.circle((560 + 40 * math.cos(rad), 225 + 18 * math.sin(rad)), 6, fill=ACC)


def _bg_classroom(cv, t, sx):
    cv.rect((0, 0, LW, GROUND), (233, 223, 201))
    cv.rrect((60, 250, 660, 650), 14, fill=(44, 86, 70), outline=(140, 100, 60), w=16)
    cv.rect((90, 658, 630, 672), (160, 120, 80))
    cv.rrect((110, 664, 150, 676), 3, fill=(245, 245, 235))


def _bg_sunset(cv, t, sx):
    cv.grad(0, GROUND, (255, 214, 150), (255, 140, 100))
    cv.circle((360, GROUND - 20), 170, fill=(255, 232, 140))
    cv.circle((360, GROUND - 20), 130, fill=(255, 205, 100))
    off = (sx * 0.3) % 720
    for o in (-off, -off + 720):
        cv.polygon([(o, GROUND), (o, 840), (o + 180, 790), (o + 400, 850), (o + 600, 800), (o + 720, 840),
                    (o + 720, GROUND)], fill=(150, 90, 100))


def _bg_ocean(cv, t, sx):
    cv.grad(0, GROUND, (110, 200, 240), (50, 130, 190))
    for i in range(9):
        x = 70 + (i * 83) % 600
        y = GROUND - ((t * (30 + i * 6) + i * 140) % (GROUND - 40))
        cv.circle((x, y), 8 + (i % 3) * 5, outline=(235, 248, 255), w=3)
    for x in (60, 640):
        for k in range(3):
            cv.line((x + k * 16, GROUND), (x + k * 16 + 10 * math.sin(t * 2 + k), GROUND - 140 + k * 20), 8, (60, 160, 100))


def _bg_space(cv, t, sx):
    cv.rect((0, 0, LW, GROUND), (8, 10, 28))
    _stars(cv, t)
    cv.circle((560, 330), 96, fill=(206, 122, 86))
    cv.circle((528, 304), 18, fill=(190, 104, 70))
    cv.polygon([(430, 360), (690, 300), (690, 322), (430, 382)], fill=(240, 210, 160))
    cv.circle((560, 330), 96, outline=(206, 122, 86), w=1)
    for x, rr in ((90, 40), (330, 28), (560, 50)):
        cv.circle((x, GROUND + 70), rr, fill=(58, 60, 82))


def _bg_evening(cv, t, sx):
    cv.grad(0, GROUND, (12, 16, 44), (44, 56, 108))
    _stars(cv, t, 50, 600)
    cv.circle((590, 210), 56, fill=(250, 244, 210))
    cv.circle((572, 198), 52, fill=(12, 20, 50))   # هلال
    cv.circle((590, 210), 56, outline=(250, 244, 210), w=1)
    off = (sx * 0.3) % 720
    for o in (-off, -off + 720):
        cv.polygon([(o, GROUND), (o, 830), (o + 200, 780), (o + 440, 840), (o + 720, 800), (o + 720, GROUND)],
                   fill=(24, 40, 60))


BACKGROUNDS = {"room": _bg_room, "outdoor": _bg_outdoor, "city": _bg_city, "lab": _bg_lab,
               "classroom": _bg_classroom, "sunset": _bg_sunset, "ocean": _bg_ocean,
               "space": _bg_space, "evening": _bg_evening}


def _draw_background(cv, t, sx):
    sc = cv.theme.get("scene")
    if sc:
        BACKGROUNDS[sc](cv, t, sx)
        cv.rect((0, GROUND, LW, LH), cv.theme["ground"])
        edge = tuple(int(c * 0.75) for c in cv.theme["ground"])
        cv.rect((0, GROUND, LW, GROUND + 7), edge)
    else:
        cv.line((40, GROUND + 4), (LW - 40, GROUND + 4), 4, cv.theme["ground"])


# ------------------------------------------------------------------ أغراض
def _prop_tree(cv, x, gy, t):
    cv.rrect((x - 15, gy - 190, x + 15, gy), 4, fill=(130, 90, 60), outline=cv.ink, w=4)
    for dx, dy, r in ((0, -240, 78), (-52, -190, 56), (52, -190, 56)):
        cv.circle((x + dx, gy + dy), r, fill=(70, 160, 80), outline=cv.ink, w=4)


def _prop_tv(cv, x, gy, t):
    cv.rrect((x - 85, gy - 215, x + 85, gy - 95), 10, fill=(35, 35, 42), outline=cv.ink, w=4)
    cols = ((90, 160, 230), (240, 190, 80), (120, 200, 140))
    cv.rrect((x - 72, gy - 203, x + 72, gy - 107), 6, fill=cols[int(t * 1.5) % 3])
    cv.line((x - 55, gy - 95), (x - 66, gy), 8, (60, 60, 70))
    cv.line((x + 55, gy - 95), (x + 66, gy), 8, (60, 60, 70))


def _prop_table(cv, x, gy, t):
    cv.line((x - 82, gy - 110), (x - 82, gy), 9, (140, 96, 56))
    cv.line((x + 82, gy - 110), (x + 82, gy), 9, (140, 96, 56))
    cv.rrect((x - 100, gy - 130, x + 100, gy - 108), 5, fill=(176, 124, 74), outline=cv.ink, w=4)


def _prop_bed(cv, x, gy, t):
    cv.rrect((x - 120, gy - 70, x + 120, gy - 28), 6, fill=(150, 100, 60), outline=cv.ink, w=4)
    cv.rrect((x - 112, gy - 102, x + 112, gy - 68), 10, fill=(240, 240, 250), outline=cv.ink, w=4)
    cv.rrect((x - 104, gy - 124, x - 44, gy - 98), 10, fill=(255, 255, 255), outline=cv.ink, w=4)
    cv.rrect((x - 30, gy - 106, x + 112, gy - 68), 8, fill=(110, 150, 220), outline=cv.ink, w=4)
    cv.rect((x - 112, gy - 28, x - 96, gy), (110, 70, 40))
    cv.rect((x + 96, gy - 28, x + 112, gy), (110, 70, 40))


def _prop_door(cv, x, gy, t):
    cv.rrect((x - 55, gy - 270, x + 55, gy), 6, fill=(160, 108, 62), outline=cv.ink, w=5)
    cv.rrect((x - 36, gy - 245, x + 36, gy - 150), 4, outline=(120, 76, 40), w=4)
    cv.rrect((x - 36, gy - 130, x + 36, gy - 30), 4, outline=(120, 76, 40), w=4)
    cv.circle((x + 38, gy - 135), 7, fill=YELLOW, outline=cv.ink, w=2)


def _prop_flask(cv, x, gy, t):
    cv.polygon([(x - 15, gy - 175), (x + 15, gy - 175), (x + 15, gy - 112), (x + 58, gy - 4), (x - 58, gy - 4),
                (x - 15, gy - 112)], fill=(236, 248, 250), outline=cv.ink, w=4)
    cv.polygon([(x - 36, gy - 62), (x + 36, gy - 62), (x + 58, gy - 4), (x - 58, gy - 4)], fill=(110, 200, 150))
    for i in range(3):
        cv.circle((x - 14 + i * 14, gy - 20 - ((t * 40 + i * 17) % 50)), 5, outline=(240, 255, 245), w=2)


def _prop_trophy(cv, x, gy, t):
    cv.rrect((x - 55, gy - 50, x + 55, gy), 6, fill=(120, 80, 50), outline=cv.ink, w=4)
    cv.rect((x - 9, gy - 100, x + 9, gy - 50), (220, 170, 40))
    cv.polygon([(x - 52, gy - 175), (x + 52, gy - 175), (x + 36, gy - 100), (x - 36, gy - 100)],
               fill=YELLOW, outline=cv.ink, w=4)
    cv.circle((x - 58, gy - 150), 16, outline=(220, 170, 40), w=6)
    cv.circle((x + 58, gy - 150), 16, outline=(220, 170, 40), w=6)


def _prop_chair(cv, x, gy, t):
    cv.line((x - 44, gy - 92), (x - 44, gy), 8, (140, 96, 56))
    cv.line((x + 44, gy - 92), (x + 44, gy), 8, (140, 96, 56))
    cv.rrect((x - 52, gy - 112, x + 52, gy - 90), 5, fill=(190, 130, 80), outline=cv.ink, w=4)
    cv.rrect((x - 52, gy - 230, x - 36, gy - 92), 5, fill=(190, 130, 80), outline=cv.ink, w=4)


def _prop_lamp(cv, x, gy, t):
    cv.rect((x - 4, gy - 260, x + 4, gy), (90, 90, 100))
    cv.rrect((x - 34, gy - 8, x + 34, gy + 2), 4, fill=(90, 90, 100))
    cv.polygon([(x - 52, gy - 250), (x + 52, gy - 250), (x + 32, gy - 315), (x - 32, gy - 315)],
               fill=(250, 222, 120), outline=cv.ink, w=4)


def _prop_book(cv, x, gy, t):
    for i, (col, w) in enumerate(((ACC, 110), (BLUE, 96), (GREEN, 104))):
        cv.rrect((x - w / 2 + (i % 2) * 6, gy - 26 * (i + 1), x + w / 2 + (i % 2) * 6, gy - 26 * i), 4,
                 fill=col, outline=cv.ink, w=3)


PROPS = {"tree": _prop_tree, "tv": _prop_tv, "table": _prop_table, "bed": _prop_bed, "door": _prop_door,
         "flask": _prop_flask, "trophy": _prop_trophy, "chair": _prop_chair, "lamp": _prop_lamp,
         "book": _prop_book}

CAMERAS = ("in", "out", "none")
POSE_NAMES = tuple(POSES)
ICON_NAMES = tuple(ICONS)
THEME_NAMES = tuple(THEMES)
PROP_NAMES = tuple(PROPS)


# ------------------------------------------------------------------ الكاميرا
def _camera(cv, z, cx, cy, ox=0.0, oy=0.0):
    """تكبير/تحريك سلس بنقطة مركزية (affine) على كامل الإطار."""
    if abs(z - 1.0) < 0.001 and not ox and not oy:
        return
    S = cv.S
    W2, H2 = cv.size
    w, h = W2 / z, H2 / z
    x0 = min(max(cx * S - w / 2 + ox * S, 0), W2 - w)
    y0 = min(max(cy * S - h / 2 + oy * S, 0), H2 - h)
    cv.im = cv.im.transform((W2, H2), Image.Transform.AFFINE, (1 / z, 0, x0, 0, 1 / z, y0),
                            resample=Image.Resampling.BILINEAR)
    cv.d = ImageDraw.Draw(cv.im)


def _draw_board(cv, lines, t):
    pop = ease(t / 0.4)
    for i, l in enumerate(lines[:2]):
        cv.text((LW / 2, 330 + i * 68), l.upper(), 44 * (0.8 + 0.2 * pop), (246, 246, 236))


# ------------------------------------------------------------------ المشهد
def draw_scene(cv, spec, t, d, idx=0):
    chars = spec.get("chars") or [{"pose": "idle"}]
    duo = len(chars) >= 2
    sc = 0.95 if duo else 1.1
    xs = (230, 480) if duo else (LW / 2,)
    poses = [c.get("pose") for c in chars[:2]]
    scroll = t * 55 if any(p in ("walk", "run") for p in poses) else 0

    _draw_background(cv, t, scroll)

    board = spec.get("board")
    if board and cv.theme.get("scene") == "classroom":
        _draw_board(cv, [l.strip() for l in board.split("|") if l.strip()], t)

    props = list(spec.get("props") or [])[:2]
    slots = (95, 625)
    for i, name in enumerate(props):
        fn = PROPS.get(name)
        if fn:
            fn(cv, slots[(i + len(name)) % 2] if len(props) == 1 else slots[i], GROUND, t)

    heads = []
    for i, ch in enumerate(chars[:2]):
        face = ch.get("face", 1 if i == 0 else -1) if duo else ch.get("face", 1)
        p = POSES.get(ch.get("pose"), _p_idle)(t, d)
        if face < 0:
            p = _mirror(p)
        blink = ((t + i * 1.3) % 3.4) < 0.12
        kw = dict(arms=p.get("arms", _hang()), legs=p.get("legs", ((-8, -4), (8, 4))),
                  lean=p.get("lean", 0), mouth=ch.get("mouth") or p.get("mouth", "smile"),
                  eyes=ch.get("eyes") or p.get("eyes", "dot"), look=p.get("look", 0),
                  bob=p.get("bob", 0), accessory=ch.get("accessory"), face=face,
                  brows=p.get("brows"), blink=blink)
        x = xs[i] + p.get("dx", 0)
        hc = stickman(cv, x, GROUND, sc, **kw)
        _effects(cv, ch.get("pose"), hc, sc, t, face)
        heads.append((x, hc))

    bubble = spec.get("bubble")
    icons = [] if board else list(spec.get("icons") or [])[:3]     # السبورة تشغل مكان الأيقونات
    if bubble:
        who = min(int(spec.get("bubble_who", 0)), len(heads) - 1)
        bx, hc = heads[who]
        draw_bubble(cv, bubble, bx, hc[1] - 52 * sc, spec.get("bubble_kind", "say"), t)
        icons = icons[:2]
        slots_i = ((LW / 2 - 262, 600), (LW / 2 + 262, 600))
        for i, name in enumerate(icons):
            _draw_icon(cv, name, slots_i[i][0], slots_i[i][1], 90, t, i)
    else:
        n = len(icons)
        for i, name in enumerate(icons):
            _draw_icon(cv, name, LW / 2 + (i - (n - 1) / 2) * 190, 360, 125, t, i)

    # الكاميرا: تقريب/ابتعاد بطيء + اهتزاز عند الصدمة والغضب
    cam = spec.get("camera") or ("in", "out")[idx % 2]
    prog = ease(t / max(d, 0.1))
    z = {"in": 1.0 + 0.07 * prog, "out": 1.07 - 0.07 * prog}.get(cam, 1.0)
    amp = 9 * max(0.0, 1 - t * 3) if any(p in ("shock", "angry") for p in poses) else 0.0
    _camera(cv, z, LW / 2, 640, amp * math.sin(t * 70), amp * math.cos(t * 63))

    title = spec.get("title")
    if title:
        draw_title(cv, title, t)
    draw_caption(cv, spec.get("narration", ""), t, d)


def _draw_icon(cv, name, x, y, size, t, ph):
    fn = ICONS.get(name)
    if not fn:
        return
    k = 0.5 + 0.5 * ease(t / 0.35)
    fn(cv, x, y + 8 * math.sin(t * 3 + ph), size * k, t)


# ------------------------------------------------------------------- التصيير
TRANSITION = 0.28


def render(scenes, durations, out_path, audio_path=None, width=720, default_theme="light"):
    """
    scenes: قائمة dict بوصف المشاهد.  durations: مدة كل مشهد بالثواني (quantize).
    audio_path: مسار الصوت الكامل (اختياري؛ بدونه يُضاف صمت).
    يرجّع عدد الإطارات.
    """
    scale = width / LW
    ow, oh = int(LW * scale), int(LH * scale)
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{ow}x{oh}", "-r", str(FPS), "-i", "-"]
    cmd += ["-i", audio_path] if audio_path else ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", out_path]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    total, prev = 0, None
    try:
        for si, (spec, dur) in enumerate(zip(scenes, durations)):
            theme = spec.get("theme") or default_theme
            last = None
            for fi in range(round(dur * FPS)):
                t = fi / FPS
                cv = Cv(theme, scale)
                draw_scene(cv, spec, t, dur, si)
                img = cv.finish()
                last = img
                if prev is not None and t < TRANSITION:      # انتقال انزلاقي بين المشاهد
                    p = ease(t / TRANSITION)
                    frame = Image.new("RGB", (ow, oh))
                    frame.paste(prev, (-int(p * ow), 0))
                    frame.paste(img, (int((1 - p) * ow), 0))
                    img = frame
                proc.stdin.write(img.tobytes())
                total += 1
            prev = last
    finally:
        try:
            proc.stdin.close()
        except Exception:
            pass
        proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed (code {proc.returncode})")
    return total


def preview_frame(spec, t=1.5, d=4.0, theme="light", width=720, idx=0):
    """يرجّع صورة PIL لإطار واحد (للاختبار السريع)."""
    cv = Cv(spec.get("theme") or theme, width / LW)
    draw_scene(cv, spec, t, d, idx)
    return cv.finish()
