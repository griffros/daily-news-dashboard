from __future__ import annotations

import hashlib
import re
import time
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import feedparser
import requests
from bs4 import BeautifulSoup

from .paths import LOG_FILE, SOURCES_FILE, ensure_app_dirs
from .storage import brief_path, load_json, save_json


CATEGORIES = (
    "AI Models / Artificial Intelligence",
    "Technology",
    "Economics & Policy",
    "Personal Finance / Wealth Building",
)

TOTAL_ARTICLES = 10
TARGET_PER_CATEGORY = 2
MAX_ITEMS_PER_FEED = 18
MAX_ARTICLES_PER_SOURCE = 2
REQUEST_TIMEOUT_SECONDS = 15
MAX_ARTICLE_AGE_DAYS = 14

BLOCKED_TERMS = {
    "advertisement", "sponsored", "coupon", "deal", "deals", "promo",
    "gift guide", "best cheap", "black friday", "cyber monday", "prime day",
    "streaming deal", "celebrity", "trailer", "recap", "what to watch",
    "live updates", "quiz", "shopping", "merch", "giveaway",
}

LOW_VALUE_TITLE_PATTERNS = (
    r"\b\d+ things\b",
    r"\beverything announced\b",
    r"\bhow to watch\b",
    r"\bwhere to buy\b",
    r"\brumor\b",
)

SIGNIFICANCE_TERMS = {
    "launch", "released", "unveiled", "announced", "funding", "acquires",
    "merger", "lawsuit", "regulation", "policy", "rates", "inflation",
    "jobs", "employment", "earnings", "markets", "security", "breach",
    "model", "agent", "open-source", "benchmark", "chips", "semiconductor",
    "data center", "productivity", "mortgage", "retirement", "tax", "debt",
    "credit", "investing", "savings", "wealth", "tariff", "federal reserve",
}

CATEGORY_TERMS = {
    "AI Models / Artificial Intelligence": {
        "ai": 7, "artificial intelligence": 9, "model": 8, "llm": 9,
        "agent": 8, "openai": 9, "anthropic": 9, "google deepmind": 8,
        "meta ai": 8, "nvidia": 7, "inference": 7, "training": 7,
        "benchmark": 7, "rag": 6, "automation": 6, "robot": 5,
    },
    "Technology": {
        "software": 6, "cybersecurity": 8, "security": 7, "chip": 7,
        "semiconductor": 8, "cloud": 6, "startup": 6, "platform": 5,
        "device": 5, "engineering": 6, "privacy": 6, "data": 5,
        "robotics": 7, "quantum": 7, "battery": 6,
    },
    "Economics & Policy": {
        "federal reserve": 10, "interest rate": 9, "inflation": 9,
        "monetary policy": 10, "labor market": 9, "employment": 8,
        "tariff": 8, "regulation": 7, "policy": 7, "gdp": 8,
        "deficit": 8, "housing": 7, "central bank": 8, "wages": 7,
    },
    "Personal Finance / Wealth Building": {
        "investing": 9, "retirement": 9, "401(k)": 9, "ira": 8,
        "mortgage": 8, "credit score": 8, "credit card": 6,
        "savings": 8, "budget": 7, "debt": 8, "tax": 8,
        "wealth": 8, "portfolio": 8, "etf": 8, "market": 5,
    },
}

ACTION_TERMS = {
    "Personal Finance / Wealth Building": "Review whether this changes a savings, debt, mortgage, tax, or investing decision you expect to make soon.",
    "Economics & Policy": "Watch how this could affect rates, prices, job prospects, business conditions, or regulation over the next few months.",
    "AI Models / Artificial Intelligence": "Track whether this changes which AI tools, model capabilities, or automation workflows are worth learning or using.",
    "Technology": "Look for the practical product, security, infrastructure, or market impact rather than just the launch headline.",
}


@dataclass(frozen=True)
class Source:
    name: str
    category: str
    url: str
    quality: int = 75


def run_daily_update(target_date: date | None = None, force: bool = True) -> dict[str, Any]:
    ensure_app_dirs()
    target_date = target_date or date.today()
    sources = load_sources()
    candidates, feed_errors = collect_candidates(sources)
    deduped = dedupe_articles(candidates)
    selected = select_articles(deduped)
    brief = build_brief(target_date, selected, sources, feed_errors, len(candidates), len(deduped))
    path = brief_path(target_date)

    if path.exists() and not force:
        return load_json(path, {})

    save_json(path, brief)
    write_log(brief, path)
    return brief


def load_sources() -> list[Source]:
    raw_sources = load_json(SOURCES_FILE, [])
    sources: list[Source] = []
    for item in raw_sources:
        category = item.get("category", "")
        if category not in CATEGORIES:
            continue
        sources.append(Source(
            name=item.get("name", "Unknown Source"),
            category=category,
            url=item.get("url", ""),
            quality=int(item.get("quality", 75)),
        ))
    return sources


def collect_candidates(sources: list[Source]) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    session = requests.Session()
    session.headers.update({
        "User-Agent": "DailyNewsDashboard/2.0 (+local desktop RSS reader)"
    })
    candidates: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []

    for source in sources:
        try:
            response = session.get(source.url, timeout=REQUEST_TIMEOUT_SECONDS)
            response.raise_for_status()
            parsed = feedparser.parse(response.content)
            if parsed.bozo and not parsed.entries:
                raise ValueError(str(parsed.bozo_exception))
            candidates.extend(parse_feed_entries(source, parsed.entries[:MAX_ITEMS_PER_FEED]))
        except Exception as error:
            errors.append({"source": source.name, "url": source.url, "error": str(error)})

    return candidates, errors


def parse_feed_entries(source: Source, entries: list[Any]) -> list[dict[str, Any]]:
    parsed_articles: list[dict[str, Any]] = []
    fetched_at = datetime.now(UTC).isoformat(timespec="seconds")

    for entry in entries:
        title = clean_text(entry.get("title", "")).strip()
        raw_summary = entry.get("summary") or entry.get("description") or entry.get("subtitle") or ""
        summary = clean_text(raw_summary)
        url = normalize_url(entry.get("link", ""))
        published = parse_entry_datetime(entry)

        if should_skip(title, summary, url, published):
            continue

        score, breakdown, matched_topics = score_article(
            title=title,
            summary=summary,
            source=source,
            published=published,
        )

        article_id = stable_id(url, title)
        parsed_articles.append({
            "id": article_id,
            "title": title,
            "source": source.name,
            "category": source.category,
            "url": url,
            "link": url,
            "published_at": published.isoformat(timespec="seconds") if published else "",
            "published_display": format_published(published),
            "rss_summary": trim_words(summary, 95),
            "summary": build_summary(title, summary, source.category),
            "why_it_matters": build_why_it_matters(title, summary, source.category),
            "practical_takeaway": ACTION_TERMS[source.category],
            "score": score,
            "score_breakdown": breakdown,
            "matched_topics": matched_topics,
            "fetched_at": fetched_at,
        })

    return parsed_articles


def clean_text(text: str) -> str:
    soup = BeautifulSoup(text or "", "html.parser")
    cleaned = soup.get_text(" ", strip=True)
    cleaned = cleaned.replace("\u2019", "'").replace("\u2018", "'")
    cleaned = cleaned.replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\s+", " ", cleaned).strip()


def normalize_url(url: str) -> str:
    if not url:
        return ""
    parsed = urlparse(url.strip())
    blocked_params = {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "fbclid", "mc_cid", "mc_eid"}
    query = urlencode([(key, value) for key, value in parse_qsl(parsed.query) if key not in blocked_params])
    normalized = parsed._replace(query=query, fragment="")
    return urlunparse(normalized)


def should_skip(title: str, summary: str, url: str, published: datetime | None) -> bool:
    combined = f"{title} {summary}".lower()
    if not title or len(title) < 12 or not url:
        return True
    if len(summary.split()) < 5:
        return True
    if is_outdated(published):
        return True
    if any(term in combined for term in BLOCKED_TERMS):
        return True
    return any(re.search(pattern, title.lower()) for pattern in LOW_VALUE_TITLE_PATTERNS)


def is_outdated(published: datetime | None) -> bool:
    if not published:
        return False
    return datetime.now(UTC) - published > timedelta(days=MAX_ARTICLE_AGE_DAYS)


def parse_entry_datetime(entry: Any) -> datetime | None:
    for key in ("published_parsed", "updated_parsed", "created_parsed"):
        value = entry.get(key)
        if value:
            return datetime.fromtimestamp(time.mktime(value), UTC)

    for key in ("published", "updated", "created"):
        value = entry.get(key)
        if value:
            try:
                parsed = parsedate_to_datetime(value)
                if parsed.tzinfo is None:
                    parsed = parsed.replace(tzinfo=UTC)
                return parsed.astimezone(UTC)
            except (TypeError, ValueError):
                continue
    return None


def score_article(title: str, summary: str, source: Source, published: datetime | None) -> tuple[int, dict[str, int], list[str]]:
    combined = f"{title} {summary}".lower()
    source_score = round(source.quality * 0.18)
    recency_score = calculate_recency_score(published)
    relevance_score, matched_topics = calculate_relevance_score(combined, source.category)
    significance_score = min(18, sum(3 for term in SIGNIFICANCE_TERMS if term in combined))
    depth_score = 5 if len(summary.split()) >= 25 else 2
    title_specificity_score = 5 if has_specific_signal(title) else 0
    penalty = calculate_penalty(combined)

    total = source_score + recency_score + relevance_score + significance_score + depth_score + title_specificity_score - penalty
    score = max(1, min(100, int(total)))
    breakdown = {
        "source_quality": source_score,
        "recency": recency_score,
        "keyword_relevance": relevance_score,
        "practical_significance": significance_score,
        "summary_depth": depth_score,
        "specificity": title_specificity_score,
        "penalty": penalty,
    }
    return score, breakdown, matched_topics


def calculate_recency_score(published: datetime | None) -> int:
    if not published:
        return 7
    age = datetime.now(UTC) - published
    if age <= timedelta(days=1):
        return 22
    if age <= timedelta(days=2):
        return 19
    if age <= timedelta(days=4):
        return 15
    if age <= timedelta(days=7):
        return 10
    if age <= timedelta(days=14):
        return 5
    return 1


def calculate_relevance_score(text: str, category: str) -> tuple[int, list[str]]:
    matched: list[str] = []
    score = 0
    for term, weight in CATEGORY_TERMS[category].items():
        if term in text:
            score += weight
            matched.append(term)
    return min(30, score), matched[:8]


def has_specific_signal(title: str) -> bool:
    title_lower = title.lower()
    if re.search(r"\b\d+(\.\d+)?%?\b", title):
        return True
    companies = ("openai", "anthropic", "microsoft", "google", "meta", "nvidia", "apple", "amazon", "federal reserve", "bls")
    return any(company in title_lower for company in companies)


def calculate_penalty(text: str) -> int:
    penalty = 0
    if "opinion" in text or "column" in text:
        penalty += 4
    if "rumor" in text:
        penalty += 6
    if "newsletter" in text:
        penalty += 3
    return penalty


def dedupe_articles(candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_url: dict[str, dict[str, Any]] = {}
    for article in candidates:
        url = article["url"]
        if url not in by_url or article["score"] > by_url[url]["score"]:
            by_url[url] = article

    deduped: list[dict[str, Any]] = []
    fingerprints: set[str] = set()
    for article in sorted(by_url.values(), key=lambda item: item["score"], reverse=True):
        fingerprint = title_fingerprint(article["title"])
        if fingerprint in fingerprints:
            continue
        fingerprints.add(fingerprint)
        deduped.append(article)
    return deduped


def title_fingerprint(title: str) -> str:
    words = re.findall(r"[a-z0-9]+", title.lower())
    stop_words = {"the", "a", "an", "to", "of", "and", "for", "in", "on", "with", "new", "why", "how"}
    useful = sorted(word for word in words if word not in stop_words and len(word) > 2)
    return " ".join(useful[:12])


def select_articles(candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    ranked = sorted(candidates, key=lambda article: article["score"], reverse=True)
    selected: list[dict[str, Any]] = []
    selected_ids: set[str] = set()
    source_counts: dict[str, int] = {}

    for category in CATEGORIES:
        category_articles = [article for article in ranked if article["category"] == category and article["score"] >= 45]
        for article in category_articles:
            if len([item for item in selected if item["category"] == category]) >= TARGET_PER_CATEGORY:
                break
            if can_select(article, selected_ids, source_counts):
                add_selected(article, selected, selected_ids, source_counts)

    for article in ranked:
        if len(selected) >= TOTAL_ARTICLES:
            break
        if article["score"] < 35 and len(selected) >= 8:
            continue
        if can_select(article, selected_ids, source_counts):
            add_selected(article, selected, selected_ids, source_counts)

    for index, article in enumerate(sorted(selected, key=lambda item: item["score"], reverse=True), start=1):
        article["rank"] = index
    return sorted(selected, key=lambda item: item["rank"])


def can_select(article: dict[str, Any], selected_ids: set[str], source_counts: dict[str, int]) -> bool:
    if article["id"] in selected_ids:
        return False
    return source_counts.get(article["source"], 0) < MAX_ARTICLES_PER_SOURCE


def add_selected(article: dict[str, Any], selected: list[dict[str, Any]], selected_ids: set[str], source_counts: dict[str, int]) -> None:
    selected.append(article)
    selected_ids.add(article["id"])
    source_counts[article["source"]] = source_counts.get(article["source"], 0) + 1


def build_brief(
    target_date: date,
    articles: list[dict[str, Any]],
    sources: list[Source],
    feed_errors: list[dict[str, str]],
    raw_candidate_count: int,
    deduped_candidate_count: int,
) -> dict[str, Any]:
    category_counts = {category: 0 for category in CATEGORIES}
    for article in articles:
        category_counts[article["category"]] += 1

    return {
        "app_version": "2.0.0",
        "date": target_date.isoformat(),
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "article_count": len(articles),
        "selection_method": "balanced_category_targets_then_highest_score_overall",
        "categories": list(CATEGORIES),
        "category_counts": category_counts,
        "source_count": len(sources),
        "raw_candidate_count": raw_candidate_count,
        "deduped_candidate_count": deduped_candidate_count,
        "feed_errors": feed_errors,
        "articles": articles,
    }


def build_summary(title: str, summary: str, category: str) -> str:
    sentences = [sentence.strip() for sentence in re.split(r"(?<=[.!?])\s+", summary) if sentence.strip()]
    summary_text = " ".join(sentences[:2]) if sentences else summary
    trimmed = trim_words(summary_text, 72)
    if trimmed:
        return trimmed
    return f"{title} is a current {category.lower()} development selected from a high-quality RSS source."


def build_why_it_matters(title: str, summary: str, category: str) -> str:
    text = f"{title} {summary}".lower()
    if category == "AI Models / Artificial Intelligence":
        if "agent" in text:
            return "Agentic AI changes how work is delegated, monitored, and evaluated, which makes it more practical than a generic model-launch headline."
        return "AI model and company developments can quickly affect tools, costs, product roadmaps, and the skills worth building next."
    if category == "Technology":
        if "security" in text or "breach" in text:
            return "Security and infrastructure shifts can create immediate operational risk, so they are worth separating from lower-value product noise."
        return "Technology developments matter most when they change infrastructure, product strategy, privacy, security, or adoption patterns."
    if category == "Economics & Policy":
        return "Economic and policy signals can affect rates, hiring, prices, regulation, and the broader conditions around business and personal decisions."
    return "Personal finance stories are strongest when they point to a decision you can make or monitor around saving, debt, credit, taxes, housing, or investing."


def trim_words(text: str, max_words: int) -> str:
    words = text.split()
    if len(words) <= max_words:
        return text
    return " ".join(words[:max_words]).rstrip(" ,.;:") + "..."


def format_published(published: datetime | None) -> str:
    if not published:
        return "Date unavailable"
    local_dt = published.astimezone()
    return local_dt.strftime("%b %d, %Y")


def stable_id(url: str, title: str) -> str:
    value = url or title
    return hashlib.sha1(value.encode("utf-8")).hexdigest()[:16]


def write_log(brief: dict[str, Any], path: Any) -> None:
    ensure_app_dirs()
    lines = [
        f"Updated: {brief['created_at']}",
        f"Brief: {path}",
        f"Articles: {brief['article_count']}",
        f"Candidates: {brief['raw_candidate_count']} raw, {brief['deduped_candidate_count']} deduped",
        f"Feed errors: {len(brief['feed_errors'])}",
    ]
    LOG_FILE.write_text("\n".join(lines), encoding="utf-8")
