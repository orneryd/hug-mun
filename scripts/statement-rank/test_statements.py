import unittest
from itertools import combinations

from alternatives import minimal
from statement import choose, mentions, project


class SupportTests(unittest.TestCase):
    def test_every_monotone_rule_with_four_inputs(self):
        universe = set(range(4))
        subsets = [
            frozenset(s) for n in range(5) for s in combinations(sorted(universe), n)
        ]
        rules = 0
        for mask in range(1 << len(subsets)):
            supported = {s for j, s in enumerate(subsets) if mask & (1 << j)}
            if any((s | {x}) not in supported for s in supported for x in universe - s):
                continue
            rules += 1
            groups = set(map(frozenset, minimal(universe, supported.__contains__)))
            self.assertEqual(
                groups, {x for x in supported if not any(y < x for y in supported)}
            )
            for remaining in subsets:
                self.assertEqual(
                    any(g <= remaining for g in groups), remaining in supported
                )
        self.assertEqual(rules, 168)

    def test_alternate_longer_branch(self):
        self.assertEqual(
            minimal([1, 2, 3], lambda s: 1 in s or {2, 3} <= s), [(1,), (2, 3)]
        )

    def test_cannot_mix_two_assertions(self):
        text = "A bike broke. A van stopped."
        a = mentions(
            text,
            [
                [
                    [0, 1, "a", "DET", "det", 1, ""],
                    [2, 4, "bike", "NOUN", "nsubj", 2, ""],
                    [7, 5, "break", "VERB", "ROOT", 2, ""],
                ],
                [
                    [14, 1, "a", "DET", "det", 1, ""],
                    [16, 3, "van", "NOUN", "nsubj", 2, ""],
                    [20, 7, "stop", "VERB", "ROOT", 2, ""],
                ],
            ],
        )
        self.assertEqual(choose({"van", "bike"}, a, a[1:]), (14, 27, 14, 27))
        self.assertEqual(choose({"bike"}, a, a), (0, 12, 0, 12))
        with self.assertRaises(ValueError):
            choose({"bike"}, a[:1], a[1:])

    def test_projection(self):
        def probe(req):
            self.assertEqual([r["Text"] for r in req["Reports"]], ["a", "b", "x", "c"])
            self.assertEqual(len({r["ID"] for r in req["Reports"]}), 4)
            return {"Joint": req["Links"][1], "Checked": 1}

        data = (
            probe,
            "query",
            [1.0],
            3,
            {"k": "ax", "m": "b", "n": "c"},
            {"k": 3, "m": 2, "n": 1},
            {"k": [1.0], "m": [2.0], "n": [3.0]},
        )
        self.assertEqual(
            project(*data, [["k", "m"], ["k", "n"]], [[0, 1, 0, 1], [1, 2, 0, 1]]),
            (["k", "n"], 4),
        )
        self.assertEqual(project(*data, [], []), ([], 0))
        with self.assertRaises(AssertionError):
            project(*data, [["k", "m"]], [[0, 5, 0, 1]])
        with self.assertRaises(AssertionError):
            project(*data, [["m", "k"]], [[0, 1, 0, 1]])

    def test_incomplete_pair_cannot_answer(self):
        data = (
            "query",
            [1.0],
            2,
            {"a": "A", "b": "B"},
            {"a": 2, "b": 1},
            {"a": [1.0], "b": [1.0]},
            [["a", "b"]],
            [[0, 1, 0, 1]],
        )
        self.assertEqual(project(lambda _: {"Joint": None}, *data), ([], 0))
        with self.assertRaises(AssertionError):
            project(lambda _: {"Joint": ["p0s0"], "Checked": 1}, *data)
