"""Moteur TTS 100% open source avec Piper.
Remplace Edge-TTS et gTTS (qui dépendent de services cloud).
"""
import os
import subprocess
import tempfile
from typing import Optional

from .config import Config
from .logger import Logger

# Mapping langue -> modèle Piper
PIPER_MODELS = {
    "ar": ("ar_JO-kareem-medium", "ar"),
    "en": ("en_US-lessac-medium", "en"),
    "fr": ("fr_FR-siwis-medium", "fr"),
    "es": ("es_ES-davefx-medium", "es"),
    "de": ("de_DE-thorsten-medium", "de"),
    "pt": ("pt_BR-faber-medium", "pt"),
    "it": ("it_IT-riccardo-x_low", "it"),
    "ja": ("ja_JP-hts_nisae_7007-medium", "ja"),
    "zh": ("zh_CN-huayan-medium", "zh"),
}


def _get_model_path(model_name: str) -> Optional[str]:
    """Trouve le chemin du modèle Piper."""
    # Chercher dans plusieurs emplacements
    search_paths = [
        os.path.join(Config.MODELS_DIR, "piper", f"{model_name}.onnx"),
        os.path.join(Config.BASE_DIR, "models", "piper", f"{model_name}.onnx"),
        os.path.join(os.path.expanduser("~"), ".local", "share", "piper-tts", f"{model_name}.onnx"),
        os.path.join("/usr", "share", "piper-tts", f"{model_name}.onnx"),
    ]

    for path in search_paths:
        if os.path.exists(path):
            return path

    return None


def generate_audio_piper(text: str, output_path: str, language: str = "en") -> Optional[str]:
    """Génère l'audio avec Piper TTS (offline, gratuit).

    Args:
        text: Texte à synthétiser
        output_path: Chemin de sortie WAV
        language: Code langue (ar, en, fr, ...)

    Returns:
        Chemin du fichier audio ou None en cas d'erreur
    """
    model_info = PIPER_MODELS.get(language, PIPER_MODELS["en"])
    model_name = model_info[0]

    model_path = _get_model_path(model_name)
    if not model_path:
        Logger.error(f"Piper model not found for language '{language}': {model_name}")
        Logger.info(f"Download from: https://huggingface.co/rhasspy/piper-voices/tree/v1.0.0")
        return None

    try:
        # Utiliser l'interface en ligne de commande de Piper
        cmd = [
            "piper",
            "--model", model_path,
            "--output_file", output_path,
        ]

        # Écrire le texte dans un fichier temporaire
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write(text)
            text_file = f.name

        # Lire depuis le fichier
        with open(text_file, "r", encoding="utf-8") as f:
            result = subprocess.run(
                cmd, stdin=f, capture_output=True, text=True, timeout=120
            )

        os.unlink(text_file)

        if result.returncode != 0:
            Logger.error(f"Piper TTS failed: {result.stderr[:500]}")
            return None

        if os.path.exists(output_path) and os.path.getsize(output_path) > 1024:
            Logger.success(f"Audio generated with Piper ({language}): {model_name}")
            return output_path

    except FileNotFoundError:
        Logger.error("Piper not installed. Run: pip install piper-tts")
    except subprocess.TimeoutExpired:
        Logger.error("Piper TTS timed out (>2 min)")
    except Exception as e:
        Logger.error(f"Piper TTS error: {e}")

    return None


def generate_audio(text: str, output_path: str, language: str = "en") -> Optional[str]:
    """Génère l'audio TTS (Piper uniquement, 100% open source).

    Args:
        text: Texte à synthétiser
        output_path: Chemin de sortie (sera en WAV)
        language: Code langue

    Returns:
        Chemin du fichier audio
    """
    # S'assurer que le dossier de sortie existe
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    # Forcer l'extension .wav pour Piper
    if not output_path.endswith(".wav"):
        output_path = output_path.rsplit(".", 1)[0] + ".wav"

    return generate_audio_piper(text, output_path, language)
