import unittest

import numpy as np

from continue_paths import insert
from reply_paths import baseline, protected, ranked, votes


class PathTests(unittest.TestCase):
    def test_absent_parent_and_price(self):
        result = baseline(
            ["a", "b", "c"],
            {"a": "r", "c": "s"},
            dict.fromkeys("abcrs", 25),
            {"a", "c", "s"},
        )
        self.assertEqual(ranked(result, set()), ["b", "r"])
        self.assertEqual(ranked(result, {"r"}), ["r", "b"])
        self.assertEqual(set(result), {"b", "r"})

    def test_window(self):
        w = {"window": ["b", "c"], "guided": ["b"], "pool": ["b", "d"], "direct": ["a"]}
        v = votes(w)
        self.assertEqual(v["guided"], {"a", "b"})
        self.assertEqual(v["combined"], {"a", "b", "d"})
        with self.assertRaises(AssertionError):
            votes(dict(w, guided=["d"]))

    def test_slot_protection(self):
        pages = [["x", "b", "a"], [], ["c"]]
        paid = [90, 100, 50]
        result = protected(
            pages,
            paid,
            list("fedabcx"),
            dict(zip("abcdef", "rstuvw", strict=True)),
            {"a": 20, "b": 25, "c": 10, "d": 15, "e": 30, "f": 5},
            {"w": ("w", "v"), "s": ("s", "r")},
            set(),
        )
        self.assertEqual(result, ([["x", "b", "d"], [], ["c"]], [85, 100, 50]))
        self.assertEqual(pages[0][-1], "a")

    def test_spare_space(self):
        old = np.array([0, 255, 255, 255, 255], dtype=np.uint8)
        costs = np.array([31999, 31996, 32000, 31995], dtype=np.uint16)
        after, bills = insert(
            list("abcd"),
            old,
            costs,
            {"a": 5, "b": 4, "c": 1, "d": 2},
            {"a": "p", "b": "q", "c": "r", "d": "s"},
            {"r": ("r", "t")},
            {k: j for j, k in enumerate("pabcd")},
        )
        self.assertEqual(list(after), [0, 4, 2, 255, 255])
        self.assertEqual(list(bills), [31999, 32000, 32000, 32000])
        self.assertEqual(old[2], 255)
        self.assertEqual(costs[1], 31996)

    def test_expand(self):
        from continue_paths import parents_first

        votes = parents_first(
            ["a", "b", "c", "d"],
            dict(zip("abcd", "qrst", strict=True)),
            set("abcr"),
            {"q": 200, "s": 50},
            {"pool": ["t", "q"], "guided": ["s"]},
            "both",
        )
        self.assertEqual(
            votes,
            {
                "parent": ["q", "s"],
                "priced": ["s", "q"],
                "fused": ["s", "q"],
                "conditional": [],
            },
        )
