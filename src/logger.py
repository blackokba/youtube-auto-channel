import os
from datetime import datetime

from .config import Config


class Logger:
    """Simple console + daily-file logger."""

    @staticmethod
    def _log_path():
        Config.ensure_dirs()
        return os.path.join(Config.LOGS_DIR, f"{datetime.now().strftime('%Y-%m-%d')}.log")

    @staticmethod
    def _write(level, message):
        line = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] [{level}] {message}"
        try:
            with open(Logger._log_path(), "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except Exception:
            pass  # logging must never crash the app
        return line

    @staticmethod
    def info(message):
        print(Logger._write("INFO", message))

    @staticmethod
    def success(message):
        print(Logger._write("SUCCESS", f"✅ {message}"))

    @staticmethod
    def warning(message):
        print(Logger._write("WARNING", f"⚠️ {message}"))

    @staticmethod
    def error(message):
        print(Logger._write("ERROR", f"❌ {message}"))
