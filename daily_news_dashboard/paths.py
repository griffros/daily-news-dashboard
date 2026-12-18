from __future__ import annotations

import sys
from pathlib import Path


def app_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


def bundled_root() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    return app_root()


ROOT_DIR = app_root()
DATA_DIR = ROOT_DIR / "data"
BRIEFS_DIR = DATA_DIR / "briefs"
STATE_DIR = DATA_DIR / "state"
SOURCES_FILE = bundled_root() / "sources.json"
LOG_FILE = STATE_DIR / "last_update.log"


def ensure_app_dirs() -> None:
    BRIEFS_DIR.mkdir(parents=True, exist_ok=True)
    STATE_DIR.mkdir(parents=True, exist_ok=True)
