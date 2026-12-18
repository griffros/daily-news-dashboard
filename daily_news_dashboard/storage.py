from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

from .paths import BRIEFS_DIR, ensure_app_dirs


def load_json(path: Path, default: Any) -> Any:
    try:
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def save_json(path: Path, data: Any) -> None:
    ensure_app_dirs()
    temp_path = path.with_suffix(path.suffix + ".tmp")
    with temp_path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)
    temp_path.replace(path)


def brief_path(day: date | str) -> Path:
    if isinstance(day, date):
        day = day.isoformat()
    return BRIEFS_DIR / f"{day}.json"


def list_brief_files() -> list[Path]:
    ensure_app_dirs()
    return sorted(BRIEFS_DIR.glob("*.json"), reverse=True)


def load_brief(path: Path) -> dict[str, Any]:
    return load_json(path, {})
