"""اختبار شبكة الأمان: إحداثيات معكوسة لا تنهار، وفشل مشهد واحد لا يوقف الفيديو. تشغيل: python tests/test_render_safety.py"""
import os
import subprocess
import sys
import tempfile
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src import stickman_wide as W
from src.stickman_engine import Cv

# 1) المضلعات الأساسية لا ترمي ValueError مهما كانت الإحداثيات
cv = Cv("light", 1.0, 1280, 720, 2)
cv.rrect((100, 300, 50, 100), 28, fill=(255, 0, 0), outline=(0, 0, 0), w=5)       # معكوس x و y
cv.rrect((10, 10, 10, 10), 50, fill=(255, 0, 0), outline=(0, 0, 0), w=9)           # صفري
cv.rrect((float("nan"), 0, 5, 5), 3, fill=(1, 1, 1))
cv.rect((50, 90, 20, 10), (0, 0, 0))
cv.circle((100, 100), -30, fill=(0, 0, 0))
cv.circle((float("nan"), 1), 5, fill=(0, 0, 0))

# 2) فشل رسم مشهد واحد -> إطار بديل والفيديو يكتمل
real_draw = W.draw_scene


def flaky(cv_, spec, t, d, idx=0, bg_cache=None):
    if spec.get("_boom"):
        raise ValueError("y1 must be greater than or equal to y0")
    return real_draw(cv_, spec, t, d, idx, bg_cache)


scenes = [{"theme": "room", "chars": [{"pose": "talk"}], "narration": "First scene works fine here."},
          {"theme": "outdoor", "chars": [{"pose": "shock"}], "narration": "This scene is forced to crash.", "_boom": True},
          {"theme": "lab", "chars": [{"pose": "think"}], "narration": "Third scene works fine again."}]
out = os.path.join(tempfile.mkdtemp(), "t.mp4")
logs = []
with mock.patch.object(W, "draw_scene", side_effect=flaky), \
     mock.patch.object(W.Logger, "error", side_effect=lambda m: logs.append(m)):
    n = W.render_wide(scenes, [1.0, 1.0, 1.0], out, None, width=320, fps=10, workers=1)
assert n == 30 and os.path.getsize(out) > 1000, n
dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out]))
assert abs(dur - 3.0) < 0.2, dur
assert logs and "Scene 1" in logs[0] and "ValueError" in logs[0], logs        # سُجّل المشهد والسبب
assert sum("Scene 1" in l for l in logs) >= 1
print("RENDER SAFETY TESTS PASSED")
