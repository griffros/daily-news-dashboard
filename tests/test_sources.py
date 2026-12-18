import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from edition import sources

FEED = b"""<rss><channel><item><title>Results</title>
<link>https://arstechnica.com/news/1</link>
<description><![CDATA[<script>alert(1)</script><p>Plain &amp; safe.</p>]]></description>
</item><item><link>https://evil.example/news</link><title>Bad host</title></item>
</channel></rss>"""

ROBOTS = (200, {}, b"User-agent: *\nDisallow: /private")


class SourceTest(unittest.TestCase):
    def setUp(self):
        self.source = next(r for r in sources.registry() if r["id"] == "ars")
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        sleep = patch.object(sources.time, "sleep")
        sleep.start()
        self.addCleanup(sleep.stop)

    def test_restricted(self):
        for bad in ["javascript:alert(1)", "file://x", "http://test.com@evil.com",
                    "https://test.com:9999", "https://test.com\\evil", "https://test.com\nx"]:
            self.assertFalse(sources.safe_url(bad))
        for bad in ["127.0.0.1", "192.168.0.1", "169.254.169.254", "::1", "10.0.0.1"]:
            with patch.object(sources.socket, "getaddrinfo", return_value=[(0,0,0,0,(bad,443))]):
                self.assertFalse(sources.safe_url("https://example.org/x"))

    def test_context_and_namespaced_dates(self):
        self.assertEqual(sources.classify("Chatbot lawsuit over lost savings", "Business"), "AI")
        self.assertEqual(sources.classify("Banks raise savings rates", "Business"), "Money")
        self.assertEqual(sources.classify("Insurer confirms security incident", "Business"), "Security")
        feed = FEED.replace(b'<rss>', b'<rss xmlns="urn:example">').replace(
            b'<title>Results', b'<published>2026-12-10T17:00:00-05:00</published><title>Results')
        self.assertEqual(sources.parse(feed, self.source, "")[0]['published'], "2026-12-10T22:00:00+00:00")

    def test_redirect(self):
        with patch.object(sources, "PublicConnection") as conn:
            response = conn.return_value.getresponse.return_value
            response.status = 302
            response.getheader.return_value = "https://127.0.0.1/news"
            with self.assertRaises(ValueError):
                sources._get(self.source["url"])
            conn.assert_called_once()

    def test_markup_missing_date_and_metadata(self):
        rows = sources.parse(FEED, self.source, "2025-01-01")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["published"], "")
        self.assertEqual(rows[0]["text"], "Plain & safe.")
        self.assertEqual(sources.parse(FEED, dict(self.source, allowed="metadata"), "")[0]["text"], "")
        with self.assertRaises(ValueError):
            sources.parse(b'<!DOCTYPE rss><rss/>', self.source, "")

    def test_failures(self):
        cases = [((429, {}, b""), "HTTP 429"), ((200, {}, b"<rss>"), "Malformed XML"),
                 ((403, {}, b""), "HTTP 403"), (TimeoutError(), "Network or feed error")]
        for i, (reply, expected) in enumerate(cases):
            with patch.object(sources, "_get", side_effect=[ROBOTS, reply]):
                rows, health = sources._read(self.path, dict(self.source, id=str(i)))
                self.assertEqual(rows, [])
                self.assertEqual(health["status"], expected)

    def test_cache(self):
        with patch.object(sources, "_get", side_effect=[ROBOTS, (200, {"If-None-Match":"tag"}, FEED)]) as get:
            rows, _ = sources._read(self.path, self.source)
            cached, info = sources._read(self.path, self.source)
            self.assertEqual(rows, cached)
            self.assertEqual(info["status"], "Cached")
            self.assertEqual(get.call_count, 2)
        cached_path = self.path / "ars.json"
        state = json.loads(cached_path.read_text())
        state["next"] = 0
        cached_path.write_text(json.dumps(state))
        with patch.object(sources, "_get", side_effect=[ROBOTS, (304, {}, b"")]) as get:
            self.assertEqual(sources._read(self.path, self.source)[0], rows)
            self.assertEqual(get.call_args.args[1]["If-None-Match"], "tag")
