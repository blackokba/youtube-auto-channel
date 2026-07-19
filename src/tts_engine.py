"""Moteur TTS avec fallback intelligent.
Priorité: Piper (offline) → gTTS (cloud gratuit) → Audio silencieux
"""
import os
import subprocess
import tempfile
import wave
import struct
from typing import Optional

from .config import Config
from .logger import Logger

# Mapping langue -> (repo HF, nom_fichier)
# Les modèles sont sur différents repos HF - certains sur rhasspy, d'autres sur Trelis
PIPER_MODELS = {
    "ar": ("speaches-ai/piper-ar_JO-kareem-medium", "ar_JO-kareem-medium.onnx"),
    "en": ("rhasspy/piper-voices", "en/en_US-lessac/medium/en_US-lessac-medium.onnx"),
    "fr": ("rhasspy/piper-voices", "fr/fr_FR-siwis/medium/fr_FR-siwis-medium.onnx"),
    "es": ("rhasspy/piper-voices", "es/es_ES-davefx/medium/es_ES-davefx-medium.onnx"),
    "de": ("rhasspy/piper-voices", "de/de_DE-thorsten/medium/de_DE-thorsten-medium.onnx"),
    "pt": ("rhasspy/piper-voices", "pt/pt_BR-faber/medium/pt_BR-faber-medium.onnx"),
    "it": ("rhasspy/piper-voices", "it/it_IT-riccardo/x_low/it_IT-riccardo-x_low.onnx"),
    "ja": ("rhasspy/piper-voices", "ja/ja_JP-hts_nisae_7007/medium/ja_JP-hts_nisae_7007-medium.onnx"),
    "zh": ("Trelis/piper-zh-cn-huayan-medium", "zh_CN-huayan-medium.onnx"),
}

# Langues supportées par gTTS (fallback)
GTTS_LANG_CODES = {
    "ar": "ar", "en": "en", "fr": "fr", "es": "es",
    "de": "de", "pt": "pt", "it": "it", "ja": "ja", "zh": "zh-CN",
}


def _get_model_path(model_name: str) -> Optional[str]:
    """Trouve le chemin du modèle Piper."""
    search_paths = [
        os.path.join(Config.MODELS_DIR, "piper", model_name),
        os.path.join(Config.BASE_DIR, "models", "piper", model_name),
    ]
    for path in search_paths:
        if os.path.exists(path):
            return path
    return None


def _generate_silent_audio(output_path: str, duration: float = 30.0, sample_rate: int = 22050) -> str:
    """Génère un fichier audio WAV silencieux."""
    num_samples = int(duration * sample_rate)
    with wave.open(output_path, 'w') as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(struct.pack('<' + 'h' * num_samples, *([0] * num_samples)))
    return output_path


def generate_audio_piper(text: str, output_path: str, language: str = "en") -> Optional[str]:
    """Génère l'audio avec Piper TTS (offline)."""
    model_info = PIPER_MODELS.get(language)
    if not model_info:
        Logger.warning(f"No Piper model mapping for language '{language}'")
        return None

    repo, model_file = model_info
    model_path = _get_model_path(model_file)
    if not model_path:
        Logger.warning(f"Piper model file not found: {model_file}")
        return None

    try:
        cmd = ["piper", "--model", model_path, "--output_file", output_path]

        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write(text)
            text_file = f.name

        with open(text_file, "r", encoding="utf-8") as f:
            result = subprocess.run(cmd, stdin=f, capture_output=True, text=True, timeout=120)

        os.unlink(text_file)

        if result.returncode != 0:
            Logger.warning(f"Piper TTS failed: {result.stderr[:300]}")
            return None

        if os.path.exists(output_path) and os.path.getsize(output_path) > 1024:
            Logger.success(f"Audio generated with Piper ({language})")
            return output_path

    except FileNotFoundError:
        Logger.warning("Piper binary not found")
    except Exception as e:
        Logger.warning(f"Piper TTS error: {e}")

    return None


def generate_audio_gtts(text: str, output_path: str, language: str = "en") -> Optional[str]:
    """Génère l'audio avec gTTS (cloud gratuit, fallback)."""
    try:
        from gtts import gTTS
        gtts_lang = GTTS_LANG_CODES.get(language, language)
        Logger.info(f"Generating audio with gTTS ({gtts_lang})...")
        tts = gTTS(text=text, lang=gtts_lang, slow=False)
        tts.save(output_path)

        if os.path.exists(output_path) and os.path.getsize(output_path) > 1024:
            Logger.success(f"Audio generated with gTTS ({language})")
            return output_path
    except ImportError:
        Logger.warning("gTTS not installed. Run: pip install gTTS")
    except Exception as e:
        Logger.warning(f"gTTS failed: {e}")

    return None


def generate_audio(text: str, output_path: str, language: str = "en", 
                   video_duration: float = 30.0) -> Optional[str]:
    """Génère l'audio TTS avec cascade de fallbacks.

    Ordre: Piper → gTTS → Audio silencieux
    """
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    if not output_path.endswith(".wav"):
        output_path = output_path.rsplit(".", 1)[0] + ".wav"

    # Essayer Piper d'abord
    result = generate_audio_piper(text, output_path, language)
    if result:
        return result

    # Fallback sur gTTS
    Logger.info(f"Falling back to gTTS for language '{language}'...")
    result = generate_audio_gtts(text, output_path, language)
    if result:
        return result

    # Dernier recours: audio silencieux
    Logger.warning(f"All TTS failed. Generating silent audio ({video_duration}s)...")
    return _generate_silent_audio(output_path, duration=video_duration)
