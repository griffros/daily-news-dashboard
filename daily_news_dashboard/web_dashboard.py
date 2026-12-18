from __future__ import annotations

import os
import webbrowser
from datetime import date, datetime
from pathlib import Path
from typing import Any

import webview

from .paths import DATA_DIR, bundled_root
from .pipeline import CATEGORIES, run_daily_update
from .storage import brief_path, list_brief_files, load_brief


class DashboardApi:
    def initial_state(self) -> dict[str, Any]:
        files = list_brief_files()
        today_path = brief_path(date.today())
        selected = today_path if today_path.exists() else (files[0] if files else None)
        return {
            "dates": [path.stem for path in files],
            "categories": list(CATEGORIES),
            "brief": load_brief(selected) if selected else self.empty_brief(),
        }

    def load_brief(self, day: str) -> dict[str, Any]:
        path = brief_path(day)
        return load_brief(path) if path.exists() else self.empty_brief()

    def refresh_today(self) -> dict[str, Any]:
        brief = run_daily_update(date.today(), force=True)
        return {
            "brief": brief,
            "dates": [path.stem for path in list_brief_files()],
        }

    def open_article(self, url: str) -> bool:
        if not url:
            return False
        webbrowser.open(url)
        return True

    def open_data_folder(self) -> bool:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        os.startfile(DATA_DIR)  # type: ignore[attr-defined]
        return True

    @staticmethod
    def empty_brief() -> dict[str, Any]:
        return {
            "date": date.today().isoformat(),
            "created_at": "",
            "article_count": 0,
            "source_count": 0,
            "feed_errors": [],
            "articles": [],
        }


def main() -> None:
    web_root = bundled_root() / "daily_news_dashboard" / "web"
    index_path = web_root / "index.html"
    if not index_path.exists():
        raise FileNotFoundError(f"Dashboard front end not found: {index_path}")

    window = webview.create_window(
        "Daily News Dashboard",
        index_path.as_uri(),
        js_api=DashboardApi(),
        width=1620,
        height=1020,
        min_size=(1080, 720),
        background_color="#050807",
    )
    webview.start(debug=False, private_mode=False)

