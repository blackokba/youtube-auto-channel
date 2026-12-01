"""اختبار سريع: يرسم كل الوضعيات والأيقونات والثيمات للتأكد أنها لا تنهار.
تشغيل:  python tests/test_engine.py [مجلد_الإخراج]"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image
from src.stickman_engine import (POSE_NAMES, ICON_NAMES, THEME_NAMES, ACCESSORIES,
                                 preview_frame)

out = sys.argv[1] if len(sys.argv) > 1 else "/tmp"
W = 240


def sheet(items, name, cols=6):
    ims = [i.resize((W, int(W * 1280 / 720))) for i in items]
    rows = (len(ims) + cols - 1) // cols
    h = ims[0].size[1]
    s = Image.new("RGB", (cols * W, rows * h), (255, 255, 255))
    for k, im in enumerate(ims):
        s.paste(im, ((k % cols) * W, (k // cols) * h))
    s.save(os.path.join(out, name))
    print("saved", name, len(items))


poses = [preview_frame({"chars": [{"pose": p}], "narration": p}, t=1.3, d=4) for p in POSE_NAMES]
sheet(poses, "sheet_poses.png")

icons = [preview_frame({"chars": [{"pose": "idle"}], "icons": [i], "narration": i}, t=1.0) for i in ICON_NAMES]
sheet(icons, "sheet_icons.png")

mix = []
for k, th in enumerate(THEME_NAMES):
    mix.append(preview_frame({"theme": th, "chars": [{"pose": "laugh", "accessory": ACCESSORIES[k % 4]},
                                                      {"pose": "tickle", "accessory": ACCESSORIES[(k + 1) % 4]}],
                              "title": "WHY DO ONIONS|MAKE YOU CRY?", "bubble": "HA HA HA!",
                              "narration": "Cutting an onion breaks its cells and mixes chemicals."}, t=1.2))
mix.append(preview_frame({"chars": [{"pose": "think"}], "bubble": "I PREDICTED IT SO IGNORE IT",
                          "bubble_kind": "think", "icons": ["bulb", "check"], "narration": "test"}, t=1.5))
sheet(mix, "sheet_mix.png")
print("OK")
