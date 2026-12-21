import json
import os
import unittest
from pathlib import Path

from read_slot import compile_focus, compile_request, read, segments, state, words
from removal import mask_effect
from report_slot import clock


def fixture():
    cases = json.loads(Path(__file__).with_name("controls.json").read_text())
    parsed = json.loads(Path(os.environ["SLOT_PARSES"]).read_text())
    return [(text, ts, kind) for (text, kind), [ts] in zip(cases, parsed, strict=True)]


class TestSlot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = fixture()

    def test_pairs(self):
        self.assertEqual(len(self.rows), 18)
        baseline = []
        for i, (t, ts, expected) in enumerate(self.rows):
            with self.subTest(t=t):
                self.assertEqual(compile_focus(t, ts)["kind"], expected)
                if compile_request(t, ts)["kind"] != expected:
                    baseline.append(i)
        self.assertEqual(baseline, [2, 3, 7, 8, 12, 13, 14, 16, 17])

    def get(self, i, u, a=""):
        text, ts, _ = self.rows[i]
        docs = {"u": (u, words(u)), "a": (a, words(a))}
        result = read(
            compile_focus(text, ts),
            [("u", "a")],
            docs,
            lambda k: segments(docs[k][0]),
            {"u"},
        )
        self.assertIsNone(result["decision"])
        return result

    def test_subject_and_detail(self):
        for text, expected in [
            ("Tara's bicycle color is green.", "no_subject"),
            ("Mara owns a bicycle.", "no_detail"),
            ("What color is Mara's bicycle?", "no_detail"),
            ("Mara's bicycle color is green.", "candidate"),
        ]:
            self.assertEqual(state(self.get(1, text), "local", 1)[0], expected)
        self.assertEqual(
            state(self.get(7, "Budget reached 42 dollars."), "local", 1)[0], "unparsed"
        )

    def test_subject_elsewhere(self):
        trace = self.get(1, "Mara owns a bicycle. The color of the car is blue.")
        self.assertEqual(state(trace, "exchange", 1)[0], "candidate")
        self.assertEqual(state(trace, "local", 1)[0], "no_detail")

    def test_reply(self):
        trace = self.get(1, "Mara owns a bicycle.", "Mara's bicycle color is unknown.")
        self.assertEqual(state(trace, "user", 1)[0], "no_detail")
        self.assertEqual(state(trace, "local", 1), ("candidate", [0]))
        _, lead, user, held = trace["evidence"][0]
        self.assertEqual((lead[0], user, held), ("a", False, True))
        self.assertIn("negative", lead[7])

    def test_time(self):
        trace = self.get(4, "Mara will collect the bicycle on February 3, 2025.")
        self.assertEqual(state(trace, "local", 0)[0], "no_subject")
        self.assertEqual(state(trace, "local", 1)[0], "candidate")
        self.assertIn("qualified", trace["evidence"][0][1][7])
        self.assertEqual(
            state(self.get(4, "Mara paid 42 dollars for her bicycle."), "local", 1)[0],
            "no_detail",
        )

    def test_removal(self):
        trace = self.get(1, "Mara's bicycle color is blue.")
        pairs = [("u", "a"), ("other", "reply")]
        self.assertEqual(mask_effect(trace, pairs, {"a"}), (True, False, True))
        self.assertEqual(mask_effect(trace, pairs, {"other"}), (False, True, False))
        self.assertEqual(mask_effect(trace, pairs, {"u", "reply"}), "unmatched")
        self.assertIsNone(
            mask_effect(self.get(1, "Mara owns a bicycle."), pairs, {"u"})
        )

    def test_receipt(self):
        self.assertEqual(clock("two minutes ago", 16), (14, "relative"))
        self.assertEqual(clock("around 9:07", 21), (7, "approximate"))
        self.assertEqual(clock("earlier", 20), (None, "unknown"))
