from datetime import datetime, timedelta, timezone
import unittest

from edition.ranking import _terms, rank

NOW = datetime(2026, 9, 9, 12, tzinfo=timezone.utc)
EVENT = [
    "Federal Reserve cuts interest rates by 25 basis points",
    "Fed lowers rates 25 bps in September",
    "Interest rates slashed by Fed after vote",
]
DISTINCT = [
    "Fed expected to cut interest rates by 25 basis points",
    "Fed raises interest rates by 25 basis points",
    "Fed launches new payments system",
    "Acme launches payments system",
    "Acme acquires Delta in $5 billion deal",
    "Acme patches payments system",
]


def article(i, title, **overrides):
    return dict(dict(
        id=str(i), title=title, text="The committee published a statement after the meeting.",
        url=f"https://example.org/{i}", source=f"Publisher {i}", topic="Economy",
        published=NOW.isoformat(), fetched=NOW.isoformat(), updated="", kind="official",
        quality=90, ai=False,
    ), **overrides)


class RankingTests(unittest.TestCase):
    def test_boilerplate_stress(self):
        from evaluate import evaluate
        result = evaluate()
        self.assertEqual((result["events"], result["false_merges"], result["missed"]), (60, 0, 0))

    def test_headline_repeat_cannot_hide_valid_excerpt(self):
        links = article(0, EVENT[0], quality=99, text=EVENT[0] + ". [...]")
        evidence = article(1, EVENT[0], quality=75, text="Members voted unanimously. [...]")
        today, _ = rank([links, evidence], [], {}, NOW)
        self.assertEqual(today[0]["source"], evidence["source"])
        self.assertEqual(today[0]["text"], "Members voted unanimously.")
        self.assertEqual(len(today[0]["evidence"]), 2)

    def test_separate_reporting_years(self):
        rows = [article(y, f"Acme publishes annual revenue for {y}") for y in (2025,2026)]
        self.assertEqual(len(rank(rows, [], {}, NOW)[0]), 2)

    def test_labeled_groups(self):
        items = [article(i, t) for i, t in enumerate(EVENT + DISTINCT)]
        selected, rest = rank(items, [], {}, NOW)
        groups = [sorted(a["id"] for a in s["evidence"]) for s in selected + rest]
        self.assertEqual(sorted(groups), [["0", "1", "2"], ["3"], ["4"], ["5"], ["6"], ["7"], ["8"]])
        self.assertEqual(rank(items[::-1], [], {}, NOW), (selected, rest))
        self.assertEqual(next(s for s in selected if len(s["evidence"]) == 3)["origins"], 1)

    def test_repeats_and_revision(self):
        first = article(1, EVENT[0])
        old, _ = rank([first], [], {}, NOW)
        tomorrow = NOW + timedelta(days=1)
        self.assertEqual(rank([article(2, EVENT[1])], old, {}, tomorrow), ([], []))
        revised = dict(first, title=EVENT[0].replace("25", "50"), updated=tomorrow.isoformat())
        new, _ = rank([revised], old, {}, tomorrow)
        self.assertIn("25 basis points", new[0]["change"])
        self.assertIn("50 basis points", new[0]["change"])
        self.assertEqual(rank([revised], new + old, {}, tomorrow), ([], []))

    def test_quality_and_eligibility(self):
        self.assertNotIn("ai", _terms("said chairman"))
        good = article(0, DISTINCT[4])
        items = [
            good, article(1, "Today's shopping deals"), article(2, "No time", published=""),
            article(3, "Title only", text=""), article(4, "Stale", published="2025-10-02T00:00:00Z"),
            article(5, "Copy", url=good["url"] + "?utm_medium=email"),
        ]
        today, explore = rank(items, [], {}, NOW)
        self.assertEqual([s["title"] for s in today], [DISTINCT[4]])
        self.assertEqual({s["title"] for s in explore}, {"No time", "Title only"})
        self.assertEqual(next(s for s in explore if s["title"] == "Title only")["text"], "")
        self.assertFalse(rank(items, [], {"duplicates": [today[0]["id"]]}, NOW)[0])

    def test_independent_reports(self):
        a = article(0, EVENT[0], text="The decision was unanimous.")
        b = article(1, EVENT[1], text="Bond markets reacted immediately after the announcement.")
        self.assertEqual(rank([a, b], [], {}, NOW)[0][0]["origins"], 2)

    def test_different_targets_and_periods(self):
        articles = [article(i, title) for i, title in enumerate([
            "Acme acquires Beta cloud division in billion dollar deal",
            "Acme acquires Delta cloud division in billion dollar deal",
            "US job growth slows in October despite rate cuts",
            "US job growth slows in November despite rate cuts",
        ])]
        self.assertEqual(len(rank(articles, [], {}, NOW)[0]), 4)

    def test_wire_copy_and_feedback(self):
        items = [article(i, EVENT[0], text=f"(Reuters) - The Fed made its decision. Story {i}")
                 for i in range(10)]
        today, _ = rank(items, [], {}, NOW)
        self.assertEqual(today[0]["origins"], 1)
        less, links = rank(items, [], {"less": [today[0]["id"]]}, NOW)
        self.assertLess((less + links)[0]["score"], today[0]["score"])
