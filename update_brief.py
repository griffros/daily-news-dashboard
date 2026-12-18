from __future__ import annotations

from datetime import date

from daily_news_dashboard.pipeline import run_daily_update


if __name__ == "__main__":
    brief = run_daily_update(date.today(), force=True)
    print(f"Saved {brief['article_count']} articles for {brief['date']}.")
