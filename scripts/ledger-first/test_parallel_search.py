"""Synthetic contrasts without benchmark answers."""

import unittest

from independent_gate import evaluate, follow
from neighbor_trial import proof
from parallel_search import combine, passage, structured, verify
from parallel_trial import tracks


class Parallel(unittest.TestCase):
    def test_merge(self):
        cases = []
        size = {1: 5, 2: 4, 3: 1, 4: 2}
        self.assertEqual(
            combine([1, 2], [1, 3, 4], size, cases, budget=8)[0], [1, 3, 4]
        )
        self.assertEqual(combine([1, 2], [4, 3], size, cases, slots=2)[0], [1, 4])
        self.assertEqual(combine([1], [3], size, cases, slots=0)[0], [])
        self.assertEqual(combine([1], [3], size, cases, budget=0)[0], [])
        self.assertEqual(combine([], [3, 3, 2], size, cases)[0], [3, 2])
        for feasible, conflict, expected in (
            ([1, 2], False, None),
            ([1], False, 1),
            ([1], True, None),
            ([2], False, None),
            ([], False, None),
        ):
            self.assertEqual(
                combine(
                    [1], [2], size, cases, slots=1, feasible=feasible, conflict=conflict
                ),
                [[1], expected],
            )
        verify(cases)

    def test_query(self):
        words = ["Mara", "discussed", "her", "first", "repair"]
        x = {"lo": 3, "hi": 5, "action": 5, "ordinal": 4, "actor": 0}
        data = {"b": x, "p3": 1}
        self.assertEqual(structured(words, data, "b", False), "her first repair")
        self.assertEqual(structured(words, data, "b", True), "Mara her first repair")
        self.assertEqual(
            structured(words, data | {"p3": 0}, "b", True), "her first repair"
        )
        self.assertFalse(structured(words, {"b": x | {"action": 2}}, "b", True))
        self.assertEqual(passage("ABC ->-> 1,1"), "ABC")
        self.assertEqual(len(passage("x" * 1100)), 1000)

    def test_tag(self):
        active = {"a": "Q5T", "b": "Q5Z", "c": "X4E"}
        self.assertEqual(tracks("Saw Q5.", active), ["a", "b"])
        self.assertEqual(tracks("At 7 PM.", active), list(active))

    def test_chain(self):
        a = {
            "turn": 1,
            "ordinal": 100,
            "occurred": True,
            "hits": 2,
            "wanted": 2,
            "identity": True,
            "compatible": True,
            "grounded": True,
            "ambiguous": False,
            "scope": "synthetic",
        }
        b = a | {"turn": 2, "ordinal": 114}
        path = follow(a, b, {100: 106, 106: 114})
        variants = [
            (b, path),
            (b | {"occurred": False}, path),
            (b | {"scope": "other"}, path),
            (b, []),
            (b | {"ordinal": 0}, path),
        ]
        cases = [{"a": a, "b": v, "path": p} for v, p in variants]
        observed = [evaluate(**item) for item in cases]
        self.assertEqual([x[-1] for x in observed], [14, None, None, None, None])
        self.assertEqual(proof("Endpoints", cases), observed)
