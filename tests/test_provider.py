"""No network or local credentials. All responses and usage are synthetic."""
import json
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from edition import provider


FACT = "The committee lowered rates by 25 basis points."
ARTICLE = dict(id="a", source="Example", published="2026-12-11", ai=True,
               text=FACT + " The vote was unanimous after two days of deliberation.")
STORY = dict(id="s", text=FACT, evidence=[ARTICLE, dict(ARTICLE, id="b", ai=False, text="Restricted.")])


def response(sentence=FACT, ref="a"):
    content = json.dumps({"claims": [{"sentence": sentence, "id": ref}]})
    return {"usage": dict(prompt_tokens=300, completion_tokens=100),
            "choices": [{"message": {"content": content}, "finish_reason": "stop"}]}


class ProviderTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.addCleanup(patch.stopall)
        self.send = patch.object(provider, "_send", return_value=response()).start()
        self.key = patch.object(provider, "os").start().getenv
        self.key.return_value = "simulated"
        clock = patch.object(provider, "date").start()
        clock.today.return_value = date(2026, 12, 18)
        self.settings = {"ai": True}

    def enrich(self, story=STORY):
        return provider.enrich(self.folder, [story], self.settings)[0]

    def test_local_defaults_and_limits(self):
        for settings in [{}, {"ai": True, "model": "unpriced"}, {"ai": True, "budget": 0.0001}]:
            self.assertEqual(provider.enrich(self.folder, [STORY], settings), [STORY])
        self.assertEqual(self.enrich({"evidence": [dict(ARTICLE, ai=False)]})["evidence"][0]["ai"], False)
        self.assertNotIn("brief", self.enrich({"evidence": [dict(ARTICLE, text="")]}))
        self.key.return_value = None
        self.assertEqual(self.enrich(), STORY)
        self.send.assert_not_called()

    def test_cache_and_usage(self):
        for _ in range(2):
            self.assertEqual(self.enrich(), {**STORY, "brief": FACT, "citations": ["a"]})
        self.send.assert_called_once()
        self.assertNotIn(b"Restricted", self.send.call_args.args[0])
        self.assertEqual(provider.status(self.folder, self.settings)["spent"], 0.000055)

    def test_false_claims(self):
        for i, sample in enumerate([response(FACT.replace("25", "50")),
                                    response(FACT.replace("basis points", "percent")),
                                    response(ref="b"), response(ref="invented"),
                                    response("The committee expects a recession.")]):
            self.send.return_value = sample
            story = {"evidence": [dict(ARTICLE, source=f"Example {i}")]}
            self.assertEqual(self.enrich(story), story)
        self.assertEqual(self.send.call_count, 5)

    def test_uncertain_failure_retains_reservation(self):
        self.send.side_effect = TimeoutError()
        self.assertEqual(self.enrich(), STORY)
        self.assertEqual(self.enrich(), STORY)
        self.send.assert_called_once()
        self.assertGreater(provider.status(self.folder, self.settings)["spent"], 0.0004)

    def test_atomic_budget(self):
        self.settings["budget"] = 0.0009
        self.send.side_effect = TimeoutError()
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(self.enrich, [{"evidence": [dict(ARTICLE, id=str(i))]} for i in range(8)]))
        self.send.assert_called_once()
        self.assertGreaterEqual(provider.status(self.folder, self.settings)["remaining"], 0)

    def test_kill_switch(self):
        def cancel(*_):
            provider.stop(self.folder)
            return response()

        self.send.side_effect = cancel
        stories = [STORY, {"evidence": [dict(ARTICLE, source="Other")]}]
        provider.enrich(self.folder, stories, self.settings)
        self.send.assert_called_once()
