import json
import unittest

from grade_spans import delivered
from read_slot import words

from compact import cue, project, variants


class EventDelivery(unittest.TestCase):
    def test_subject_and_context(self):
        text = (
            "Old. " * 70
            + "Earlier report. Mara repaired the bicycle. The claim was withdrawn. "
            + "Later. " * 65
        )
        a = text.index("Mara")
        v = text.index("repaired")
        b = text.index("bicycle")
        frame = [a, b + 8, v, v + 8, "repair", [a, a + 4], [b, b + 7], []]
        raw = ["u4", "user", "t", text]
        payloads = {}
        choices, _ = variants(
            raw, words("bicycle"), {}, None, ["u6"], [frame], [], [], payloads=payloads
        )
        for arm, blob in payloads.items():
            self.assertEqual(len(blob), choices[arm][0])
        row = json.loads(payloads["context"])
        self.assertEqual(row[6], text[row[4] : row[5]])
        self.assertEqual(row[7:9], ["review", ["u6"]])
        self.assertEqual(row[9], [[v, v + 8], [a, a + 4], [b, b + 7], []])
        self.assertIn("withdrawn", row[6])
        self.assertNotIn("withdrawn", json.loads(payloads["event"])[6])
        self.assertIsNone(choices["protect"][1])

    def test_values(self):
        text = "Bicycle. Deadline March 18. " + "Unrelated. " * 70
        a = text.index("March")
        raw = ["u1", "user", None, text]
        payloads = {}
        choices, _ = variants(
            raw,
            words("bicycle"),
            {},
            None,
            [],
            [],
            [{"Lo": a, "Hi": a + 8, "Unit": "calendar"}],
            [],
            payloads=payloads,
        )
        self.assertEqual(
            json.loads(payloads["event"])[10], [[a, a + 8, "calendar", "due_cue"]]
        )
        for arm, expected in [("single", False), ("event", True), ("context", True)]:
            self.assertEqual(
                delivered([("u1", a, a + 8)], set(), {"u1": choices[arm][1]}), expected
            )
        self.assertEqual(cue("scheduled for ", 14, "calendar"), "plan_cue")
        self.assertEqual(cue("on ", 3, "calendar"), "unbound_date")
        self.assertEqual(cue("", 0, "identifier"), "unbound")
        self.assertEqual(cue("", 0, "clock"), "unbound")

    def test_reply(self):
        raw = ["a2", "assistant", None, "Bicycle. " + "Context. " * 60]
        replies = [
            ["u1", 4, 11, 0, 7, ["bicycle"], False],
            ["u0", 3, 10, 0, 7, ["bicycle"], True],
        ]
        payloads = {}
        choices, _ = variants(
            raw, words("bicycle"), {}, "u1", [], [], [], replies, payloads=payloads
        )
        row = json.loads(payloads["protect"])
        self.assertEqual(row[11], [[0, 7, 4, 11]])
        self.assertEqual(row[3], "u1")
        self.assertEqual(choices["protect"], choices["context"])
        with self.assertRaises(AssertionError):
            project(raw, None, 0, 3, [], None, [[2, 4]], [])

    def test_short_and_empty(self):
        for text in ("", "Yes.", "A" * 300):
            choices, _ = variants(
                ["u", "user", None, text], words("bicycle"), {}, None, [], [], [], []
            )
            self.assertTrue(all(not span for _, span in choices.values()))


class Replacement(unittest.TestCase):
    def test_fields_and_challenges(self):
        from substitute import allowed

        self.assertTrue(allowed([1, 9], [(1, 5), (5, 9)], False))
        self.assertFalse(allowed([1, 8], [(1, 5), (5, 9)], False))
        self.assertFalse(allowed([1, 9], [(2, 2)], False))
        self.assertFalse(allowed([1, 9], [(1, 8)], True))

    def test_protected_selection(self):
        from collections import Counter, defaultdict

        from substitute import choose

        original = [["u1", 100, None], ["a2", 90, None], ["u3", 80, None]]
        choices = [[k, 30, [2, 10]] for k, _, _ in original]
        prices = {"u1": 100, "a2": 90, "u3": 80, "a4": 50}
        result = choose(
            original,
            choices,
            prices,
            ["a4"],
            {"u1", "u3"},
            {"u1": [(3, 9)], "u3": [(5, 10)]},
            {"u3"},
            270,
            defaultdict(Counter),
        )
        self.assertEqual(result["review"], original)
        self.assertEqual(result["fixed"], [choices[0], *original[1:]])
        self.assertEqual(result["indexed"], [*result["fixed"], ["a4", 50, None]])
        self.assertEqual(result["users"], result["indexed"])

    def test_cost_of_review(self):
        from collections import Counter, defaultdict

        from substitute import choose

        original = [["u1", 80, None], ["a2", 50, None]]
        prices = {"u1": 95, "a2": 50, "u3": 30}
        plan = choose(
            original,
            [],
            prices,
            ["u3"],
            {"u1", "u3"},
            {},
            {"u1"},
            130,
            defaultdict(Counter),
        )
        self.assertEqual(plan["review"], [["u1", 95, None], ["u3", 30, None]])
        self.assertEqual(plan["indexed"], plan["review"])

    def test_omission_notice(self):
        from substitute import notice

        predicate = [0, 20, 12, 15, "deny", [], [], ["negative_cue"]]
        self.assertIsNone(notice("u1", [0, 12], [predicate]))
        self.assertEqual(
            json.loads(notice("u1", [10, 15], [predicate])),
            ["u1", "read_source", "omitted_predicates", 0],
        )
        predicate[7] = []
        self.assertEqual(json.loads(notice("u1", [0, 12], [predicate]))[-1], 1)
