"""
tts_engine.py - يحوّل النص لصوت.
الأولوية: Piper TTS (مجاني، offline، جودة عالية).
Fallback: gTTS (يحتاج انترنت، لكن أضمن فـ CI لو Piper طاح).
كيرجّع (audio_path, duration_seconds).
"""
import os
import subprocess

from src.config import Config
from src.logger import Logger

# خرائط: كود اللغة -> (اسم نموذج Piper, كود لغة gTTS)
LANG_MAP = {
    "en": ("en_US-lessac-medium", "en"),
    "fr": ("fr_FR-siwis-medium", "fr"),
    "es": ("es_ES-davefx-medium", "es"),
    "de": ("de_DE-thorsten-medium", "de"),
    "pt": ("pt_BR-faber-medium", "pt"),
    "it": ("it_IT-riccardo-x_low", "it"),
    "ja": ("ja_JP-hts_nisae_7007-medium", "ja"),
    "zh": ("zh_CN-huayan-medium", "zh-CN"),
    "ar": ("ar_JO-kareem-medium", "ar"),
}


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


def _try_piper(text, output_path, language):
    model_name, _ = LANG_MAP.get(language, LANG_MAP["en"])
    model_path = os.path.join(Config.MODELS_DIR, f"{model_name}.onnx")

    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Piper model not found: {model_path}")

    cmd = ["piper", "--model", model_path, "--output_file", output_path]
    result = subprocess.run(cmd, input=text, text=True, capture_output=True, timeout=60)
    if result.returncode != 0:
        raise RuntimeError(result.stderr)
    if not os.path.exists(output_path) or os.path.getsize(output_path) == 0:
        raise RuntimeError("Piper produced empty file")


def _try_gtts(text, output_path, language):
    from gtts import gTTS
    _, gtts_lang = LANG_MAP.get(language, LANG_MAP["en"])
    tts = gTTS(text=text, lang=gtts_lang)
    mp3_path = output_path.rsplit(".", 1)[0] + ".mp3"
    tts.save(mp3_path)

    # توحيد الصيغة لـ wav باش يخدم مع ffmpeg apad فـ terminal_shorts_generator
    subprocess.run(
        ["ffmpeg", "-y", "-i", mp3_path, output_path],
        check=True, capture_output=True,
    )
    os.remove(mp3_path)


def generate_audio(text, output_path, language="en"):
    """
    يرجّع (path, duration) عند النجاح، أو (None, 0.0) عند الفشل الكامل.
    """
    try:
        _try_piper(text, output_path, language)
        Logger.success(f"Audio generated with Piper ({language})")
    except Exception as e:
        Logger.warning(f"Piper TTS failed: {e}")
        Logger.info(f"Falling back to gTTS for language '{language}'...")
        try:
            _try_gtts(text, output_path, language)
            Logger.success(f"Audio generated with gTTS ({language})")
        except Exception as e2:
            Logger.error(f"gTTS also failed: {e2}")
            return None, 0.0

    duration = _get_duration(output_path)
    return output_path, duration
