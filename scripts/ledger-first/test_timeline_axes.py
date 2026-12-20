"""Controls for independently scored draft events and time axes."""

import unittest
from itertools import permutations

from reopen_source_reader import size
from timeline_axes import clean, index, keywords, match, prompt
from timeline_axes_clarify import ambiguous, choose, partition
from timeline_axes_graph import day, permutation, select
from timeline_axes_search import merge


class Axes(unittest.TestCase):
    def test_choice(self):
        e = [3, 0, 1]
        late = [4, 1, 3]
        case = {"options": [[late, e], [late]], "order": [1, 0]}
        self.assertEqual(select(case, "AA"), ([e, late], "ok"))
        self.assertEqual(select(case, "XB"), ([late, None], "ok"))
        self.assertEqual(select(case, "XA"), ([e, None], "ok"))
        for x in ("BA", "A", "AAZ", "ZZ", "?", ""):
            self.assertEqual(select(case, x)[0], [None, None])
        self.assertEqual(select({"order": [0], "options": [[]]}, "X"), ([None], "ok"))

    def test_terms(self):
        bank = {
            5: [[1, 7, "bicycle chain"], [10, 17, "bicycle chain"]],
            1: [[1, 8, "chain bicycle"]],
        }
        idx = index(bank, keywords("bicycle chain"))
        self.assertFalse(match(idx, "chain"))
        rows = match(idx, "bicycle chain")
        self.assertEqual([x[:2] for x in rows], [[1, 0], [5, 0]])
        self.assertEqual(clean("2. Bicycle chain"), "Bicycle chain")
        self.assertEqual(clean("2024 was rainy"), "2024 was rainy")

    def test_timeline(self):
        for n in range(6):
            for k in range(n + 1):
                for indices in permutations(range(n), k):
                    out = permutation(n, indices)
                    self.assertEqual(sorted(out), list(range(n)))
                    self.assertEqual([out[i] for i in sorted(indices)], list(indices))
                    self.assertTrue(
                        all(i == v for i, v in enumerate(out) if i not in indices)
                    )
        with self.assertRaises(AssertionError):
            permutation(4, [3, 3])

    def test_day(self):
        def iso(y=2024, role="O", blocked=False):
            return day([0, 5, "", role, blocked, [[y, 2, 29]]])

        self.assertGreater(iso(), 0)
        for value in (
            iso(0),
            iso(2023),
            iso(role="S"),
            iso(role="D"),
            iso(blocked=True),
            day([0, 1, "", "O", False, [[2024, 1, 1], [2024, 1, 2]]]),
        ):
            self.assertEqual(value, 0)

    def test_blind(self):
        order, p = prompt(
            "question",
            ["draft", "action"],
            [[[2, 0, 99], [1, 0, 1]], []],
            {"1": [[1, 5, "first"]], "2": [[1, 5, "second"]]},
        )
        self.assertEqual(sorted(order), [0, 1])
        self.assertLessEqual(size(p), 16000)
        self.assertIn("A first\nB second", p["messages"][1]["content"])
        self.assertNotIn("99", str(p["messages"]))
        self.assertIsNone(prompt("qq" * 8000, ["draft"], [[]], {})[1])

    def test_reserve(self):
        keys = [f"u{i}" for i in range(40)]
        got = merge(keys, [[[39, 0, 2], [25, 1, 1]], [[39, 0, 2], [30, 0, 1]]])
        self.assertEqual(got[:24], keys[:24])
        self.assertEqual(got[24:27], ["u39", "u25", "u30"])
        self.assertCountEqual(got, keys)

    def test_uncertain(self):
        ids = [0, 1, 2, 3]
        cases = [{"a": i // 2, "b": i % 2} for i in ids]
        goals = [[r["a"], r["b"], r["b"]] for r in cases]
        self.assertEqual(ambiguous(goals, ids), 3)
        self.assertEqual(choose(cases, goals, ids, "fixed")[0], "a")
        self.assertEqual(choose(cases, goals, ids, "adaptive")[0], "b")
        self.assertEqual(partition(cases, ids, "b"), [[0, 2], [1, 3]])
        for group in partition(cases, ids, "b"):
            self.assertEqual(ambiguous(goals, group), 1)
            self.assertEqual(choose(cases, goals, group, "adaptive")[0], "a")
