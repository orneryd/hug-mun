import functools
import itertools
import operator
import unittest

import numpy as np
from neighbors import join
from prewrite import encode
from reserve import candidates, links, pools, reserve
from sequence_score import ordered
from timeline_axes import keywords


class TestReservation(unittest.TestCase):
    def test_all_budgets(self):
        bank = {
            "u7": [[0, 14, "sequence items"], [15, 20, "other"]],
            "u2": [[0, 7, "épisode"], [8, 15, "session"]],
            "u9": [],
        }
        want = keywords("sequence items")
        choices = candidates(bank, list(bank), want, {w: 1 for w in want})
        for budget in range(100):
            result, cost = reserve(choices, list(bank), budget)
            text, view = encode(bank, result)
            self.assertEqual(len(text), cost)
            self.assertLessEqual(cost, budget)
            self.assertTrue(
                all(a == 0 and b == len(bank[k][j][2]) for k, j, a, b in result)
            )
            if budget == 99:
                self.assertEqual(
                    {k: len(v) for k, v in view.items()}, {"u7": 2, "u2": 2}
                )

    def test_reserve_before_long_detail(self):
        result, _ = reserve({"u1": [(0, 21), (1, 6)], "u2": [(0, 6)]}, ["u1", "u2"], 24)
        self.assertEqual([(r[0], r[1]) for r in result], [("u1", 1), ("u2", 0)])

    def test_visible_neighbors(self):
        bank = {
            "u1": [[0, 5, "first"], [6, 11, "green"], [12, 18, "finish"]],
            "u3": [[0, 6, "second"]],
        }
        rows = [["u1", 0, 0, 5], ["u1", 1, 0, 5], ["u1", 2, 0, 6], ["u3", 0, 0, 6]]
        single, merged = join(bank, rows)
        self.assertEqual(len(merged["u1"]), 5)
        self.assertIn(single["u1"][0] | single["u1"][1], merged["u1"])
        self.assertEqual(single["u3"], merged["u3"])
        for part in [rows[:1] + rows[2:], rows[:1] + [["u1", 1, 1, 5]] + rows[2:]]:
            a, b = join(bank, part)
            self.assertEqual(a, b)

    def test_blocks(self):
        for size in (0, 1, 99, 100, 101, 199, 377, 401):
            keys = list(range(size))
            groups = list(pools(keys))
            self.assertEqual(functools.reduce(operator.iadd, groups, []), keys)
            self.assertTrue(all(1 <= len(row) <= 100 for row in groups))

    def test_paths(self):
        keys = ["u1", "u3", "u5", "u7"]
        terms = {k: {"topic"} for k in keys}
        heads = {k: k for k in keys}
        heads["u5"] = "u3"
        self.assertEqual(
            links(keys, np.array([[1, 0], [0, 1], [1, 0], [-1, 0]]), terms, heads),
            [["u5", "u3"], ["u5", "u1"]],
        )

    def test_order_against_exhaustive_search(self):
        choices = [{j for j in range(3) if (1 << j) & mask} for mask in range(8)]
        for rows in itertools.product(choices, repeat=4):
            expected = max(
                len(used)
                for match in itertools.product(*([None, *c] for c in rows))
                if (used := [k for k in match if k is not None]) == sorted(set(used))
            )
            self.assertEqual(ordered(rows), expected)
