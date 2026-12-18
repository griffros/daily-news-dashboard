"""Local event selection. The displayed text always comes from one identified source."""

from collections import Counter
from datetime import datetime
from functools import lru_cache
from hashlib import sha256
from math import sqrt
import re
from urllib.parse import parse_qsl, urlencode, urlsplit


WINDOWS = {"Money": 168, "Economy": 96}
STOP = set("""
the for and from with after before has have had this that its into under about
of an a to at by is as on in new over says said now how why report reports
will could would may more than amid during between through first up down
""".split())
ALIASES = {}
for group in (
    "buy buys buying bought purchase purchases acquire acquired acquires acquisition takeover",
    "raise raises raised raising hike hikes hiked increase increased increases rise rises rose climb climbs",
    "cut cuts cutting lower lowers lowered slash slashes slashed drop drops fall falls fell decline declines",
    "hold holds held keeps unchanged steady pauses",
    "launch launches launched release releases released unveil unveils unveiled debuts introduces",
    "breach breached hack hacks hacked hacking attack cyberattack",
    "approve approved approves clearance",
    "reject rejected rejects blocks blocked",
    "patch patches patched fix fixes fixed",
    "lawsuit sue sues sued",
    "rate rates",
    "job jobs",
    "bp bps",
    "fed fomc",
    "layoffs layoff",
):
    words = group.split()
    ALIASES.update(dict.fromkeys(words, words[0]))
ACTIONS = set(ALIASES.values()) - {"rate", "job", "bp", "fed"}
FORECAST = re.compile(r"\b(forecasts?|expects?|expected|predicted|prediction|estimates?|"
                      r"may|might|could|likely|poised|proposal|proposes?|plans?|considers?)\b", re.I)
SPAM = re.compile(r"\b(affiliate links?|promo code|coupon|best deals|deals of the day|"
                  r"shopping deals|save up to|sponsored content|black friday|you won't believe)\b", re.I)
WIRE = re.compile(r"^(?:[\w ,.-]{0,45}\s)?\(?(Reuters|AP|Associated Press)\)?\s*[—–:-]", re.I)
NUMBERS = re.compile(r"(?<!\w)[$€£]?\d[\d,]*(?:\.\d+)?(?:%| (?:billion|million|"
                     r"trillion|percentage points?|percent|basis points?|bps?))?", re.I)
TRACKING = {"fbclid", "gclid", "mc_cid", "mc_eid"}
PERIODS = set("january february march april may june july august september october november december q1 q2 q3 q4".split())


@lru_cache(maxsize=4096)
def _canonical(url):
    parsed = urlsplit(url)
    args = sorted((k, v) for k, v in parse_qsl(parsed.query)
                  if k.lower() not in TRACKING and not k.lower().startswith("utm_"))
    return parsed.netloc.lower().removeprefix("www.") + parsed.path.rstrip("/") + "?" + urlencode(args)


def _date(value):
    try:
        stamp = datetime.fromisoformat(value)
        return stamp if stamp.tzinfo else None
    except (ValueError, TypeError):
        return None


@lru_cache(maxsize=2048)
def _terms(value):
    value = value.lower().replace("federal reserve", "fed").replace("basis points", "bp")
    return frozenset(ALIASES.get(t, t) for t in re.findall(r"\w+", value)
                     if t not in STOP and len(t) > 1 and not t.isdigit())


def _cos(a, b):
    return len(a & b) / sqrt(len(a) * len(b)) if a and b else 0


def _match(a, b):
    """Compare to the representative only. Avoid chaining events via a broad roundup."""
    if _canonical(a["url"]) == _canonical(b["url"]):
        return True
    if bool(FORECAST.search(a["title"])) != bool(FORECAST.search(b["title"])):
        return False
    x, y = _terms(a["title"]), _terms(b["title"])
    years = [set(re.findall(r"\b20\d{2}\b", item["title"])) for item in (a,b)]
    if all(years) and years[0].isdisjoint(years[1]):
        return False
    if x & PERIODS and y & PERIODS and not x & y & PERIODS:
        return False
    if x & ACTIONS and y & ACTIONS and not x & y & ACTIONS:
        return False
    if a["title"].casefold() == b["title"].casefold():
        return True
    ta, tb = _terms(a["text"][:500]), _terms(b["text"][:500])
    common = x & y
    # Reject different named subjects when only the generic action and object match.
    def names(title):
        return _terms(" ".join(re.findall(r"\b[A-Z][\w-]+", title))) - ACTIONS
    left, right = names(a["title"]), names(b["title"])
    if left - y and right - x and (not left & right or "buy" in common):
        return False
    # Repeated publisher footers can dominate a short description.
    if not common - ACTIONS:
        return False
    if min(len(ta), len(tb)) >= 14 and _cos(ta, tb) >= .92 and (left & right or len(common) >= 3):
        return True
    if len(common) < 3:
        return False
    figures = set(NUMBERS.findall(a["title"])) & set(NUMBERS.findall(b["title"]))
    score = _cos(x, y) + .10 * bool(common & ACTIONS) + .08 * bool(figures)
    return score >= .78 or (score >= .60 and _cos(ta, tb) >= .5)


def _origins(group):
    origins, copies = set(), []
    for item in group:
        if not item["text"]:
            continue
        wire = WIRE.match(item["text"])
        origin = wire[1].lower() if wire else item["source"].lower()
        terms = _terms(item["text"][:600])
        if not any(_cos(terms, copy) >= .82 for copy in copies):
            origins.add("ap" if origin == "associated press" else origin)
            copies.append(terms)
    return len(origins)


def _change(item, old):
    """Show a direct comparison, never infer the significance of a new number."""
    if not old:
        return ""
    old_time = _date(old.get("updated")) or _date(old["published"])
    new_time = _date(item.get("updated")) or _date(item["published"])
    if not (old_time and new_time and new_time > old_time):
        return ""
    if old.get("evidence"):
        prior = old["evidence"][0]
        if (_canonical(item["url"]) != _canonical(prior["url"])
                and item["source"] != prior["source"]):
            return ""
    for key in ("title", "text"):
        before, after = old[key], item[key]
        if not before or not after:
            continue
        def context(value):
            return " ".join(NUMBERS.sub("#", value.lower()).split())
        if context(before) == context(after) and NUMBERS.findall(before) != NUMBERS.findall(after):
            return f'Previously “{before}” → now “{after}”'
    return ""


def _score(item, origins, age, change, settings):
    topic = item["topic"]
    terms = _terms(item["title"])
    scale = bool(NUMBERS.search(item["title"]))
    impact = bool(terms & {"inflation", "unemployment", "rate", "security", "breach",
                           "layoffs", "tax", "recall", "gdp", "outage", "bankruptcy"})
    preference = settings.get("weights", {}).get(topic, 1)
    followed = topic in settings.get("followed", [])
    detailed = len(item["text"].split()) >= 18
    primary = bool(re.search(r"official|primary|release|filing", item["kind"], re.I))
    inputs = {
        "impact": 5 + 5 * bool(terms & ACTIONS) + 5 * scale + 10 * impact,
        "interest": min(20, round(13 * preference) + 6 * followed),
        "trust": round(15 * max(0, min(100, item.get("quality", 70))) / 100),
        "new": 12 if change else 15,
        "evidence": (5 + 3 * detailed + 2 * primary) if item["text"] else 0,
        "freshness": round(10 * max(0, 1 - age / WINDOWS.get(topic, 72))),
        "corroboration": min(5, max(0, origins - 1) * 3),
    }
    return sum(inputs.values()), " · ".join(f"{k} {v}" for k, v in inputs.items())


def _prepare(article):
    text = re.sub(r"\s*\[(?:\.{3}|…)\]\s*$", "", article["text"]).strip()
    def words(value):
        return re.findall(r"\w+", value.casefold())
    if words(text) == words(article["title"]):
        text = ""
    return dict(article, text=text)


def rank(articles, previous, settings, now):
    """Return a small edition plus overflow links without changing any inputs."""
    groups, seen = [], set()
    recent = [s for s in previous if s.get("evidence") and _date(s.get("published"))
              and (now - _date(s["published"])).days <= 8]
    for item in sorted(map(_prepare, articles), key=lambda a: (
            bool(_date(a["published"])), bool(a["text"]), a.get("quality", 70),
            a.get("updated") or a["published"], len(a["title"]), a["id"]
    ), reverse=True):
        stamp = _date(item["published"])
        age = (now - stamp).total_seconds() / 3600 if stamp else None
        if age is not None and (age < -.25 or age > WINDOWS.get(item["topic"], 72)):
            continue
        if not item["title"].strip() or SPAM.search(item["title"] + " " + item["text"]):
            continue
        keys = {_canonical(item["url"]), (item["source"], item["id"])}
        if keys & seen:
            continue
        seen.update(keys)
        for group in groups:
            if _match(item, group[0]):
                group.append(item)
                break
        else:
            groups.append([item])

    candidates, links = [], []
    for group in groups:
        lead = group[0]
        old = next((story for story in recent if
                    any(_match(article, story["evidence"][0]) for article in group)), None)
        change = _change(lead, old)
        if old and not change:
            continue
        stamp = _date(lead["published"])
        age = max(0, (now - stamp).total_seconds() / 3600) if stamp else 999
        origins = _origins(group)
        score, reason = _score(lead, origins, age, change, settings)
        identifier = sha256(_canonical(lead["url"]).encode()).hexdigest()[:24]
        if identifier in settings.get("duplicates", []):
            continue
        if identifier in settings.get("less", []):
            score -= 30
            reason += " · feedback −30"
        story = {k: lead[k] for k in ("title", "text", "source", "topic", "published", "kind")}
        story.update(id=identifier, change=change, score=score, reason=reason,
                     origins=origins, evidence=group, updated=lead.get("updated", ""))
        if stamp and story["text"].strip() and score >= 45:
            candidates.append(story)
        else:
            links.append(story)

    selected, topics, outlets = [], Counter(), Counter()
    target = max(6, min(10, int(settings.get("target", 8))))
    while candidates and len(selected) < target:
        def priority(s):
            # A third entry must justify displacing first coverage of another subject.
            repeats = topics[s["topic"]]
            return (s["score"] - 4 * repeats - 6 * max(0, repeats-1)
                    - 5 * outlets[s["source"]], s["id"])
        best = max(candidates, key=priority)
        candidates.remove(best)
        selected.append(best)
        topics[best["topic"]] += 1
        outlets[best["source"]] += 1
    return selected, sorted(candidates + links, key=lambda s: -s["score"])
