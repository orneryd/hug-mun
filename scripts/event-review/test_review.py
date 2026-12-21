import json
import tempfile
import unittest
from pathlib import Path

from complete_review import build
from review import components, inspect, join, plan, restore, revision_links
from review_reports import relay_pairs


class ReviewTests(unittest.TestCase):
    def test_weak_leads(self):
        for clause in (
            "I withdraw my report.",
            "I was wrong.",
            "Actually this was a different Mara.",
        ):
            docs = {"a": {"content": "Mara arrived."}, "b": {"content": clause}}
            self.assertEqual(
                revision_links(["a", "b"], {"a": 1, "b": 1}, docs),
                ({"a": ["b"], "b": ["a"]}, 1),
            )
            self.assertEqual(
                revision_links(["a", "b"], {"a": 1, "b": 2}, docs), ({}, 1)
            )
            state = inspect([("a", 0, None)], {}, {}, {"a": ["b"]}, docs, {})
            self.assertEqual(
                plan(state, {"a": 0, "b": 1}, {}, {}, {"b": 9}, {}, "review")["header"][
                    0
                ],
                "unverified",
            )
        docs["b"]["content"] = "She did not arrive."
        self.assertEqual(revision_links(["a", "b"], {"a": 1, "b": 1}, docs), ({}, 0))

    def test_patch(self):
        text = "à😊something\nelse"
        span = [2, 8]
        patch = json.loads(restore(["k", None, None, text], span))
        self.assertEqual(join("k", span, text[2:8], patch), text)
        for key, s in [("j", span), ("k", [2, 7]), ("k", [1, 7])]:
            with self.assertRaises(ValueError):
                join(key, s, text[2:8], patch)

    def test_dispute(self):
        groups = components({"a": ["b", "c"], "b": ["a", "c"], "c": ["b", "a"]})
        parents = {"z": "b"}
        state = inspect([("z", 0, None)], parents, groups, {}, {}, {})
        fees = {"a": 1, "b": 1, "c": 999, "d": 1}
        rank = {"a": 1, "b": 3, "c": 2, "d": 0}
        for n, expected in [(20, "overflow"), (90, "need_sources"), (4096, "disputed")]:
            result = plan(
                state, rank, parents, groups, fees, {}, "guided", limit=n, promote=["d"]
            )
            self.assertEqual(result["header"][0], expected)
            if n == 90:
                self.assertEqual(result["header"][1], ["c"])
                self.assertEqual(result["more"], ["a", "b", "d"])
                docs = {
                    "c": {"role": "user", "time_anchor": None, "content": "x" * 8300}
                }
                extra = build(state, result, parents, groups, docs, {}, "conflicts")
                self.assertEqual(extra["pages"], 3)
                self.assertEqual(extra["add"], ["c"])

    def test_new_dispute(self):
        g = components({"a": ["b"], "b": ["a"]})
        state = inspect([], {}, g, {}, {}, {})
        result = plan(
            state,
            {"a": 0, "b": 1},
            {},
            g,
            {"a": 1, "b": 900},
            {},
            "ordinary",
            limit=100,
        )
        self.assertEqual(result["header"][:2], ["need_sources", ["b"]])

    def test_relay(self):
        with tempfile.TemporaryDirectory() as tmp:
            native = Path(tmp)
            path = native / "control/fiction/provenance.json"
            path.parent.mkdir(parents=True)
            path.write_text(
                json.dumps(
                    [{"stage": "arrival", "source": "b", "links": {"cited": ["a"]}}]
                )
            )
            raw = {k: {"received": j} for j, k in enumerate("abc")}
            for seed, want in [("a", []), ("c", [("a", "b")])]:
                self.assertEqual(relay_pairs(native, raw, "arrival", seed, {"a"}), want)
