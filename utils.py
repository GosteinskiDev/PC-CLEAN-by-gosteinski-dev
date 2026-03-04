from __future__ import annotations

from datetime import datetime
from pathlib import Path

LOG_DIR = Path("logs")
LOG_FILE = LOG_DIR / "cleaner.log"


def ensure_log_dir() -> None:
    if LOG_DIR.exists() and not LOG_DIR.is_dir():
        legacy_file = LOG_DIR.with_name(f"{LOG_DIR.name}_legacy.txt")
        LOG_DIR.rename(legacy_file)
    LOG_DIR.mkdir(parents=True, exist_ok=True)


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def format_bytes(num_bytes: int) -> str:
    value = float(num_bytes)
    units = ["B", "KB", "MB", "GB", "TB"]

    for unit in units:
        if value < 1024.0 or unit == units[-1]:
            return f"{value:.2f} {unit}"
        value /= 1024.0

    return f"{num_bytes} B"


def write_log(message: str) -> None:
    try:
        ensure_log_dir()
        line = f"[{now_str()}] {message}\n"
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(line)
    except Exception:
        # Logging failure should never stop the app.
        pass
