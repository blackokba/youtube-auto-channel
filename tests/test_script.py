"""اختبارات منطق السكريبت (بلا إنترنت): التحقق من ردود الذكاء الاصطناعي، البنك المحلي، الصوت.
تشغيل:  python tests/test_script.py"""
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.stickman_script import normalize_script, parse_json
from src.stickman_bank import STORIES
from src.audio_utils import build_voice_track, mix_music

# 1) كل القصص الجاهزة صالحة
assert len(STORIES) >= 5
for s in STORIES:
    assert 4 <= len(s["scenes"]) <= 10 and "shorts" in s["tags"], s["title"]

# 2) رد نموذج "فوضوي": ``` ومفاتيح غير معروفة وقيم خاطئة
messy = """```json
{"title": "  Why do cats purr?  ", "description": "Cats purr.", "tags": ["Cats", "#Purring"],
 "theme": "neon",
 "scenes": [
  {"narration": "Why do cats purr when they are happy and also when they are scared?",
   "chars": [{"pose": "dance", "accessory": "wizard hat"}], "icons": ["question", "unicorn"],
   "title": "WHY DO CATS PURR?", "bubble": "SHOULD BE DROPPED"},
  {"narration": "Purring is a low rumble made by rapid muscle twitches in the voice box.",
   "chars": ["point", {"pose": "laugh"}, {"pose": "idle"}], "bubble": "RUMBLE", "bubble_who": 9},
  {"narration": "Cats also purr to calm themselves, for example when they are hurt or stressed.", "pose": "think"},
  {"narration": "Researchers think the vibration may even help bones and tissues to heal.",
   "chars": [{"pose": "celebrate"}]}
 ]}
```"""
out = normalize_script(parse_json(messy))
assert out and out["theme"] == "light"
assert out["tags"][0] == "shorts" and "cats" in out["tags"] and "purring" in out["tags"]
assert "#shorts" in out["description"]
sc = out["scenes"]
assert sc[0]["chars"][0]["pose"] == "talk" and "accessory" not in sc[0]["chars"][0]
assert sc[0]["icons"] == ["question"] and "bubble" not in sc[0] and sc[0]["title"]
assert len(sc[1]["chars"]) == 2 and sc[1]["bubble_who"] == 1
assert sc[2]["chars"][0]["pose"] == "think"

# 2b) أماكن وأغراض وسبورة
rich = {"title": "t", "scenes": [
  {"narration": "Sunlight looks white but it is actually a mix of every color.", "theme": "classroom",
   "board": "WHITE LIGHT|= ALL COLORS", "bubble": "DROP ME", "props": ["tree", "spaceship", "lamp", "book"], "camera": "zoom"},
  {"narration": "Blue light scatters much more than red light in the air.", "theme": "atlantis", "camera": "out"},
  {"narration": "So blue light reaches your eyes from every direction in the sky.", "theme": "outdoor", "board": "IGNORED"},
  {"narration": "At sunset the light travels through more air so reds remain.", "theme": "sunset"}]}
r = normalize_script(rich)["scenes"]
assert r[0]["board"] and "bubble" not in r[0] and r[0]["props"] == ["tree", "lamp"] and "camera" not in r[0]
assert "theme" not in r[1] and r[1]["camera"] == "out" and "board" not in r[2] and r[3]["theme"] == "sunset"

# 3) مخرجات مرفوضة
assert normalize_script({"scenes": []}) is None
assert normalize_script({"scenes": [{"narration": "hi"}] * 5}) is None      # نص قصير جدًا
assert normalize_script("nonsense") is None

# 4) الصوت: مسار بمدة مطابقة تمامًا للمشاهد + دمج موسيقى
tmp = tempfile.mkdtemp()
files = []
for i, secs in enumerate((1.0, 2.2)):
    f = os.path.join(tmp, f"a{i}.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                    f"sine=frequency={300 + 200 * i}:duration={secs}", f], check=True)
    files.append(f)
voice = build_voice_track(files, [2.5, 3.0], os.path.join(tmp, "voice.wav"))
dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                     "-of", "csv=p=0", voice]).decode())
assert abs(dur - 5.5) < 0.05, dur
music = os.path.join(tmp, "m.wav")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=110:duration=1", music], check=True)
mixed = mix_music(voice, music, os.path.join(tmp, "mix.wav"), 5.5)
dur2 = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                      "-of", "csv=p=0", mixed]).decode())
assert mixed.endswith("mix.wav") and abs(dur2 - 5.5) < 0.1, (mixed, dur2)
print("ALL TESTS PASSED")
