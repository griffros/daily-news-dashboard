"""Small, bounded personal RSS reader. Never fetch article pages or enclosures."""
import hashlib
import ipaddress
import json
import re
import socket
import ssl
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from http.client import HTTPSConnection, HTTPException
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser
from xml.etree import ElementTree as ET

AGENT = "DailyNewsDashboard"
LIMIT = 3_000_000


def registry():
    defaults = dict(method="RSS", access="Public", allowed="excerpt", ai=False,
                    interval=900, verification="verified")
    return [{**defaults, "attribution": r["name"], **r} for r in
            json.loads(Path(__file__).with_name("registry.json").read_text("utf-8"))]


def _host(url):
    if len(url) > 2048 or re.search(r'[\s\\\x00-\x1f\x7f"<>]', url):
        raise ValueError("Invalid address")
    p = urlsplit(url)
    if (p.scheme not in ("https", "http") or not p.hostname or
            p.netloc.lower() != p.hostname or not re.fullmatch(r"[a-z0-9.-]+", p.hostname)
            or "." not in p.hostname or p.hostname.endswith((".local", ".internal", "."))):
        raise ValueError("Invalid host")
    return p.hostname


def _resolve(host):
    addresses = [r[4][0] for r in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)]
    if not addresses:
        raise ValueError("Unknown host")
    for address in addresses:
        ip = ipaddress.ip_address(address)
        if not ip.is_global or ip.is_multicast or ip.is_reserved:
            raise ValueError("Restricted address")
    return addresses[0]


def safe_url(url):
    try:
        _resolve(_host(url))
        return True
    except (OSError, ValueError, TypeError, AttributeError):
        return False


class PublicConnection(HTTPSConnection):
    def connect(self):
        # Pin this connection to the validated address while retaining TLS host checks.
        sock = socket.create_connection((_resolve(self.host), 443), self.timeout)
        self.sock = self._context.wrap_socket(sock, server_hostname=self.host)


def _get(url, headers=None, rules=None):
    host = _host(url)
    deadline = time.monotonic() + 14
    for attempt in range(3):
        if attempt:
            time.sleep(attempt)
        if urlsplit(url).scheme != "https" or _host(url) != host:
            raise ValueError("Unexpected redirect")
        if rules and not rules.can_fetch(AGENT, url):
            raise ValueError("Blocked by robots")
        con = PublicConnection(host, timeout=5)
        try:
            p = urlsplit(url)
            path = p.path + ("?" + p.query if p.query else "")
            con.request("GET", path, headers={"User-Agent": AGENT+"/2.0 (personal RSS reader)",
                                               "Accept-Encoding": "identity", **(headers or {})})
            response = con.getresponse()
            status = response.status
            if status in (301, 302, 303, 307, 308):
                url = urljoin(url, response.getheader("Location", ""))
                continue
            if status in (502, 503, 504) and not attempt and not response.getheader("Retry-After"):
                continue
            if status != 200:
                return status, {}, b""
            data = bytearray()
            while chunk := response.read1(65536):
                if len(data) + len(chunk) > LIMIT or time.monotonic() > deadline:
                    raise ValueError("Download limit")
                data.extend(chunk)
            validators = {k: response.getheader(v) for k, v in
                          [("If-None-Match", "ETag"), ("If-Modified-Since", "Last-Modified")]
                          if response.getheader(v)}
            return status, validators, bytes(data)
        except ssl.SSLCertVerificationError:
            raise
        except (OSError, HTTPException):
            if attempt:
                raise
        finally:
            con.close()
    raise ValueError("Redirect limit")


class PlainText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "iframe", "svg", "noscript", "template"}:
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in {"script", "style", "iframe", "svg", "noscript", "template"}:
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def clean(raw):
    parser = PlainText()
    parser.feed(raw or "")
    parser.close()
    return " ".join(" ".join(parser.parts).split())


def stamp(raw):
    if not raw:
        return ""
    try:
        date = parsedate_to_datetime(raw)
    except (ValueError, TypeError, OverflowError):
        try:
            date = datetime.fromisoformat(raw.strip())
        except ValueError:
            return ""
    return date.astimezone(UTC).isoformat() if date.tzinfo else ""


def classify(title, default):
    for topic, words in [
        ("Security", r"cybersecurity|security incident|data leak|breaches|breach|malware|ransomware|vulnerabilit(?:y|ies)|hackers?|phishing"),
        ("AI", r"ai|llms?|openai|anthropic|chatgpt|grok|chatbots?|artificial intelligence|machine learning"),
        ("Money", r"mortgages?|401k|retirement|credit cards?|student loans?|savings (?:rates?|accounts?|bonds?)"),
        ("Economy", r"gdp|inflation|consumer prices|unemployment|monetary policy"),
        ("Business", r"merger|acquisition|shares|earnings|stocks?|revenue|ipo"),
    ]:
        if re.search(r"\b(?:" + words + r")\b", title, re.I):
            return topic
    return default


def parse(data, spec, fetched):
    if b"\x00" in data or re.search(rb"<!DOCTYPE|<!ENTITY", data, re.I):
        raise ValueError("Unsupported XML")
    root = ET.fromstring(data)
    articles = []
    for item in root.findall(".//{*}item")[:80]:
        url = (item.findtext("{*}link") or "").strip()
        try:
            if not ("." + _host(url)).endswith("." + spec["domain"]):
                continue
        except ValueError:
            continue
        title = clean(item.findtext("{*}title"))
        if not title or len(title) > 500 or re.search(
                r"^(?:sponsored|paid content|advertisement)\b", title, re.I):
            continue
        text = clean(item.findtext("{*}description") or item.findtext("{*}summary"))
        if spec["allowed"] != "excerpt" or len(text) > 1400 or text.casefold() == title.casefold():
            text = ""
        uid = (item.findtext("guid") or "").strip() or url
        kind = spec["kind"]
        if re.match(r"^(opinion|commentary|editorial)\b", title, re.I):
            kind = "Opinion"
        elif re.search(r"\bpreprint\b", title, re.I):
            kind = "Preprint"
        articles.append(dict(
            id=hashlib.sha256((spec["id"] + ":" + uid).encode()).hexdigest(),
            title=title, text=text, source=spec["name"], url=url, kind=kind,
            topic=classify(title, spec["topic"]), quality=spec["quality"], ai=spec["ai"],
            published=stamp(item.findtext("{*}pubDate") or item.findtext("{*}published") or item.findtext("{*}date")),
            updated=stamp(item.findtext("{*}updated") or item.findtext("{*}modified")), fetched=fetched))
    return articles


def _read(folder, spec):
    path = folder / (spec["id"] + ".json")
    fingerprint = hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()
    try:
        old = json.loads(path.read_text("utf-8"))
        if not isinstance(old, dict) or old.get("config") != fingerprint:
            old = {}
    except (OSError, ValueError):
        old = {}
    health = dict(id=spec["id"], name=spec["name"], status="Unavailable", count=0,
                  lastSuccess=old.get("lastSuccess", ""))
    now = time.time()
    if now < old.get("next", 0):
        rows = old.get("rows", []) if old.get("ok") else []
        return rows, dict(health, count=len(rows), status="Cached" if rows else old.get("status", "Waiting"))
    rows = []
    state = dict(old, config=fingerprint, next=now+spec["interval"], ok=False)
    try:
        code, _, body = _get(urljoin(spec["url"], "/robots.txt"))
        if code not in (200, 404, 410):
            raise ValueError("robots HTTP " + str(code))
        robots = RobotFileParser()
        robots.parse(body.decode("utf-8", "replace").splitlines())
        delay = max(1, robots.crawl_delay(AGENT) or 0)
        if delay > 5:
            raise ValueError("Crawl delay")
        time.sleep(delay)
        code, headers, data = _get(spec["url"], old.get("headers"), robots)
        checked = datetime.now(UTC).isoformat(timespec="seconds")
        if code == 304:
            rows = old.get("rows", [])
        elif code == 200:
            rows = parse(data, spec, checked)
            state["headers"] = headers
        else:
            raise ValueError("HTTP " + str(code))
        if not rows:
            raise ValueError("No usable items")
        health.update(status="OK", count=len(rows), lastSuccess=checked)
        state.update(rows=rows, lastSuccess=checked, ok=True)
    except ET.ParseError:
        health["status"] = "Malformed XML"
    except ssl.SSLCertVerificationError:
        health["status"] = "TLS certificate error"
    except ValueError as exc:
        msg = str(exc)
        health["status"] = msg if re.fullmatch(
            r"((robots )?HTTP \d{3}|No usable items|Crawl delay|Blocked by robots|Download limit|Unexpected redirect|Unsupported XML)", msg
        ) else "Rejected feed"
        if msg.endswith("429"):
            state["next"] = now + 3600
    except (HTTPException, OSError, OverflowError, LookupError, AssertionError, RecursionError):
        health["status"] = "Network or feed error"
    state["status"] = health["status"]
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state), "utf-8")
    tmp.replace(path)
    return rows, health


def collect(folder: Path, disabled: list[str]):
    cache = folder / "feeds"
    cache.mkdir(parents=True, exist_ok=True)
    active = [s for s in registry() if s["enabled"] and s["id"] not in disabled]
    articles, health = [], []
    def isolated_read(spec):
        try:
            return _read(cache, spec)
        except Exception:
            # A damaged cache or unexpected parser failure must stay local to this feed.
            return [], dict(id=spec["id"], name=spec["name"], count=0,
                            status="Feed or cache error", lastSuccess="")

    with ThreadPoolExecutor(max_workers=5) as pool:
        for rows, info in pool.map(isolated_read, active):
            articles.extend(rows)
            health.append(info)
    return articles, health
