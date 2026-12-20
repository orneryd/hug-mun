"""Source boundaries, abstention and graph controls."""

import unittest

from choice_chain import distance
from choice_gate import check, code, encode, pair
from choice_ingest import split
from choice_reader import payload, shortlist, size


class Choice(unittest.TestCase):
    def test_no_leak(self):
        text = "I repaired it and sold it on February 1, 2024. I bought another on March 7."
        items = list(split(5, text))
        self.assertEqual(len(items), 3)
        self.assertFalse(items[0]["dates"])
        self.assertEqual(items[1]["dates"][0][:3], [2024, 2, 1])
        self.assertEqual(check(items[2], "bought"), "year")
        for a in items:
            self.assertEqual(text[a["start"] : a["end"]], a["text"])

    def test_scope(self):
        (deadline,) = split(5, "Testing was due on March 1, 2024.")
        self.assertEqual(check(deadline, "testing deadline"), "accepted")
        self.assertEqual(check(deadline, "finished testing"), "role")
        for text in (
            "I never left on May 1, 2024.",
            "Would I leave on May 1, 2024?",
            "If I finish, I will leave on May 1, 2024.",
        ):
            self.assertEqual(check(list(split(1, text))[-1], "leave"), "uncertain")
        (multi,) = split(1, "I flew between May 1, 2024 and May 2, 2024.")
        self.assertEqual(check(multi, "flew"), "multiple")

    def test_independent(self):
        bank = list(
            split(
                2, "I repaired my bike on February 1, 2024. I moved on March 1, 2024."
            )
        )
        a, b = list(shortlist(bank, ["repair bike", "moved"]))
        self.assertEqual([a, b], [[0], [1]])
        left, _ = encode(bank, a[0], "repair bike")
        right, _ = encode(bank, b[0], "moved")
        self.assertEqual(pair(left, right, True), 29)
        self.assertIsNone(pair(left, left, False))
        self.assertIsNone(pair(left, encode(bank, -1, "")[0], True))
        self.assertIsNone(pair(left, right | {"ok": False}, True))

    def test_options(self):
        p = payload("What happened?", "repair", list(split(1, "I repaired it.")), False)
        self.assertEqual(p["grammar"], "root ::= [AU]")
        self.assertLess(size(p), 16000)
        self.assertNotIn("example", p["messages"][0]["content"].lower())
        self.assertEqual(payload("", "", [], True)["grammar"], "root ::= [U]")

    def test_path(self):
        graph = {1: ("a", 2, 3), 2: ("a", 3, 5)}
        self.assertEqual(distance(graph, "a", 3, 1), 8)
        self.assertEqual(distance(graph, "a", 1, 1), 0)
        with self.assertRaises(ValueError):
            distance(graph, "b", 1, 2)
        with self.assertRaises(ValueError):
            distance({1: ("a", 1, 1)}, "a", 1, 2)

    def test_fiction(self):
        self.assertEqual(code("A car went over the line."), 3)
        self.assertEqual(code("I heard a car went over the line."), 0)
