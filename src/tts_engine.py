"""
tts_engine.py - يحوّل النص لصوت إنجليزي واضح واحترافي.
الأولوية: Piper TTS (en_US-lessac-medium، جودة عالية، offline).
Fallback: gTTS (لو Piper طاح).

بعد التوليد، كيتطبق معالجة صوتية احترافية:
  1. قص الصمت الزائد فبداية/نهاية التسجيل (silenceremove) — إحساس أنظف.
  2. توحيد مستوى الصوت (loudnorm، EBU R128) — صوت متوازن، بلا أجزاء عالية
     أو خافتة بزاف، سلس ومريح للسمع.

كيرجّع (audio_path, duration_seconds).
"""
import os
import subprocess

from src.config import Config
from src.logger import Logger

PIPER_MODEL = "en_US-lessac-medium"
AUDIO_SR = 22050


def _get_duration(path):
    try:
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", path],
            capture_output=True, text=True, check=True,
        )
        return float(result.stdout.strip())
    except Exception as e:
        Logger.warning(f"Could not read audio duration: {e}")
        return 0.0


def _try_piper(text, output_path):
    model_path = os.path.join(Config.MODELS_DIR, f"{PIPER_MODEL}.onnx")

    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Piper model not found: {model_path}")
    if not os.path.exists(model_path + ".json"):
        raise FileNotFoundError(
            f"Piper model config missing: {model_path}.json (download the .onnx.json file too)")

    cmd = ["piper", "--model", model_path, "--output_file", output_path]
    result = subprocess.run(cmd, input=text, text=True, capture_output=True, timeout=60)
    if result.returncode != 0:
        raise RuntimeError(result.stderr)
    if not os.path.exists(output_path) or os.path.getsize(output_path) == 0:
        raise RuntimeError("Piper produced empty file")


def _try_gtts(text, output_path):
    from gtts import gTTS
    tts = gTTS(text=text, lang="en")
    mp3_path = output_path.rsplit(".", 1)[0] + ".mp3"
    tts.save(mp3_path)

    subprocess.run(
        ["ffmpeg", "-y", "-i", mp3_path, output_path],
        check=True, capture_output=True,
    )
    os.remove(mp3_path)


def _make_silent(text, output_path):
    """للاختبار فقط (ALLOW_SILENT_TTS=1): صمت بمدة تقريبية حسب عدد الكلمات."""
    seconds = max(2.0, len(text.split()) * 0.38)
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
         f"anullsrc=r={AUDIO_SR}:cl=mono", "-t", f"{seconds:.2f}", output_path],
        check=True, capture_output=True,
    )


def _polish_audio(raw_path, polished_path):
    """
    معالجة احترافية: قص الصمت الزائد فالأطراف + توحيد مستوى الصوت (loudnorm)
    باش يبان الصوت واضح، سلس، وبمستوى ثابت طول التسجيل.
    """
    subprocess.run([
        "ffmpeg", "-y", "-i", raw_path,
        "-af",
        "silenceremove=start_periods=1:start_duration=0.1:start_threshold=-45dB:"
        "detection=peak,"
        "silenceremove=stop_periods=1:stop_duration=0.3:stop_threshold=-45dB:"
        "detection=peak,"
        "loudnorm=I=-16:TP=-1.5:LRA=11,"
        "highpass=f=80,lowpass=f=9000",
        "-ar", str(AUDIO_SR), "-ac", "1",
        polished_path,
    ], check=True, capture_output=True)


def generate_audio(text, output_path, language="en"):
    """
    يولّد صوت إنجليزي واضح وسلس. يرجّع (path, duration) عند النجاح،
    أو (None, 0.0) عند الفشل الكامل. حجة language محتفظ بيها للتوافق لكن
    الصوت دائمًا إنجليزي.
    """
    raw_path = output_path.rsplit(".", 1)[0] + "_raw.wav"

    try:
        _try_piper(text, raw_path)
        Logger.success("Audio generated with Piper (en)")
    except Exception as e:
        Logger.warning(f"Piper TTS failed: {e}")
        Logger.info("Falling back to gTTS (en)...")
        try:
            _try_gtts(text, raw_path)
            Logger.success("Audio generated with gTTS (en)")
        except Exception as e2:
            Logger.error(f"gTTS also failed: {e2}")
            if Config.ALLOW_SILENT_TTS:
                Logger.warning("ALLOW_SILENT_TTS=1 -> generating silent placeholder audio")
                _make_silent(text, output_path)
                return output_path, _get_duration(output_path)
            return None, 0.0

    try:
        _polish_audio(raw_path, output_path)
        os.remove(raw_path)
    except Exception as e:
        Logger.warning(f"Audio polishing failed, using raw audio: {e}")
        os.replace(raw_path, output_path)

    duration = _get_duration(output_path)
    return output_path, duration
