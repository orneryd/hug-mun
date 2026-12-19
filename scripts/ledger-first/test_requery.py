"""Synthetic counterexamples for second-pass admission, with no reference data."""

import unittest

from requery import assign, candidates, index, pack, permit, safe, seeds, verify
from requery_reports import narrow, times


def lead(uid, side=0):
    return {"uid": uid, "seed": 1, "shared": 2, "scope": "S", "side": side}


class TestRequery(unittest.TestCase):
    def test_admission(self):
        p = pack("S", [1, 2, 3], {1}, {1: 10, 2: 5, 3: 5, 4: 9}, [[lead(4)], []])
        self.assertEqual(p["after"], [1, 4])
        altered = [
            p | change
            for change in [
                {"after": [1, 4, 4], "sizes": [1, 1, 1]},
                {"after": [2, 4]},
                {"after": [1, 5]},
                {"sizes": [11, 10]},
                {"budget": 16001},
                {"before": list(range(1, 26))},
                {"after": [1, 2, 3, 4], "sizes": [1] * 4},
                {
                    "after": [1, 4, 5, 6],
                    "before": [1, 2, 3, 7],
                    "sizes": [1] * 4,
                    "leads": [lead(i) for i in (4, 5, 6)],
                },
                {"leads": []},
                *[
                    {"leads": [lead(4) | change]}
                    for change in [
                        {"seed": 2},
                        {"scope": "T"},
                        {"shared": 0},
                        {"side": 2},
                    ]
                ],
            ]
        ]
        for row in altered:
            self.assertFalse(safe(row), row)
        gate = {
            "target": "x",
            "witness": "y",
            "received": 4,
            "cut": 4,
            "relay": False,
            "symbols": 2,
            "uniqueTag": True,
            "feasible": True,
        }
        blocked = [
            gate | x
            for x in [
                {"target": "y"},
                {"received": 5},
                {"relay": True},
                {"symbols": 1},
                {"uniqueTag": False},
                {"feasible": False},
            ]
        ]
        self.assertTrue(permit(gate))
        self.assertFalse(any(map(permit, blocked)))
        choices = [[[1, 2], [1]], [[1, 2], [3]], [[1, 2], []], [[1, 2], [1, 2]]]
        self.assertEqual([assign(*x) for x in choices], [1, None, None, None])
        verify([p, *altered], [gate, *blocked], choices)

    def test_swap(self):
        sizes = {1: 5, 2: 3, 3: 3, 4: 4, 5: 5, 6: 1, 7: 30}
        ranked = [[lead(7), lead(4), lead(6)], [lead(4, 1), lead(5, 1)]]
        self.assertEqual(
            pack("S", [1, 2, 3], {1, 2}, sizes, ranked)["after"], [1, 2, 6]
        )
        self.assertEqual(pack("S", [1, 2, 3], {1}, sizes, ranked)["after"], [1, 4, 6])
        self.assertEqual(
            pack("S", [1, 2, 3], {1, 2, 3}, sizes, ranked)["after"], [1, 2, 3]
        )

    def test_identity_search(self):
        docs = {
            1: "I completed the Atlas review on March 4.",
            2: "I just completed the Atlas review on March 4, 2024.",
            3: "I completed the Delta review on March 4, 2025.",
        }
        bank, weights = index("S", docs, {})
        self.assertEqual(len(bank), 3)
        u = next(iter(bank))
        seed = seeds(
            [1],
            {"a_slot": str(2 * u), "a": "1"},
            {"a": {"review"}},
            docs,
            bank,
            weights,
        )["a"]
        got = candidates("S", "event", "a", seed, bank, weights, [1], 3)
        self.assertEqual(got[0]["uid"], 2)
        self.assertNotIn(1, [x["uid"] for x in got])
        self.assertEqual(
            seeds([1], {"a_slot": "0"}, {"a": {"unrelated"}}, docs, bank, weights), {}
        )

    def test_common_minute(self):
        dist = {("X", "A"): 3, ("X", "B"): 3}
        self.assertEqual(narrow({4, 5, 6}, [("A", {2})], dist, "X"), {5, 6})
        self.assertEqual(narrow({4, 5, 6}, [("A", {2}), ("B", {7})], dist, "X"), set())
        x = {"minute": 5, "received": 5, "place": "X"}
        self.assertEqual(times(x, "v", 5, [("v", "tag", "A", 3, 6)], dist), {4, 5})
        self.assertEqual(times(x, "v", 6, [("v", "tag", "A", 3, 6)], dist), set())
