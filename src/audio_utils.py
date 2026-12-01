"""
audio_utils.py - يجمع مقاطع التعليق الصوتي (واحد لكل مشهد) في مسار واحد
يطابق مدة كل مشهد بالضبط، مع موسيقى خلفية اختيارية هادئة.
"""
import os
import random
import subprocess

from src.logger import Logger

MUSIC_EXTS = (".mp3", ".wav", ".m4a", ".ogg")
LEAD_SECONDS = 0.15      # صمت قصير قبل بداية الكلام في كل مشهد


def build_voice_track(audio_files, durations, out_path, lead=LEAD_SECONDS):
    """
    audio_files[i] يُؤخَّر قليلًا ثم يُملأ بصمت حتى يصبح طوله durations[i] بالضبط،
    ثم تُلصق كلها بالترتيب. يرجّع out_path.
    """
    n = len(audio_files)
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for f in audio_files:
        cmd += ["-i", f]
    parts = []
    for i, dur in enumerate(durations):
        parts.append(
            f"[{i}:a]aresample=22050,aformat=sample_fmts=s16:channel_layouts=mono,"
            f"adelay={int(lead * 1000)}:all=1,apad=whole_dur={dur:.4f},atrim=0:{dur:.4f}[a{i}]"
        )
    concat = "".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[out]"
    cmd += ["-filter_complex", ";".join(parts + [concat]), "-map", "[out]", out_path]
    subprocess.run(cmd, check=True, capture_output=True)
    return out_path


def pick_music(music_dir):
    if not music_dir or not os.path.isdir(music_dir):
        return None
    files = [os.path.join(music_dir, f) for f in os.listdir(music_dir)
             if f.lower().endswith(MUSIC_EXTS)]
    return random.choice(files) if files else None


def mix_music(voice_path, music_path, out_path, total_seconds, volume=0.07):
    """يخلط موسيقى (تُعاد تلقائيًا) تحت الصوت بمستوى منخفض. يرجّع out_path أو voice_path عند الفشل."""
    try:
        fade_start = max(0.0, total_seconds - 1.5)
        cmd = [
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", voice_path, "-stream_loop", "-1", "-i", music_path,
            "-filter_complex",
            f"[1:a]volume={volume},atrim=0:{total_seconds:.3f},afade=t=out:st={fade_start:.3f}:d=1.5[m];"
            f"[0:a][m]amix=inputs=2:duration=first:normalize=0[out]",
            "-map", "[out]", out_path,
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        return out_path
    except Exception as e:
        Logger.warning(f"Music mixing failed, continuing without music: {e}")
        return voice_path
