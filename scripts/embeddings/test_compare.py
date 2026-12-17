"""Synthetic checks for matched candidates and evidence budgets."""

import copy
import unittest

from compare import MODELS, choose, pools


class Comparison(unittest.TestCase):
    def setUp(self):
        self.row = {"hits": {m: [[0, 2], [1, 4], [2, 5], [0, 1]] for m in MODELS}}
        self.row["hits"]["full"][2] = [0, 1]
        self.row["order"] = [4, 2, 1, 0]  # revised below to match the union

    def test_equal_budget(self):
        arms = pools(self.row, 6)
        self.assertEqual(len(arms), 8)
        self.assertEqual({len(v) for v in arms.values()}, {3})
        self.assertEqual(arms["m3", "feedback"], [0, 2, 1])
        self.assertEqual(arms["full", "base"], [0, 1, 2])

    def test_reranking_and_cost(self):
        feature = {"costs": [10000] * 6, "lengths": [3, 3]}
        with self.assertRaises(ValueError):
            choose(self.row, feature)
        self.row["order"] = [2, 1, 0]
        plan = choose(self.row, feature)
        self.assertEqual(plan["mini", "feedback", "ranked"], [1, 2])
        self.assertEqual(plan["mini", "feedback", "packed"], [0, 2])
        self.assertEqual(plan["full", "dense", "top40"], [0, 1])

    def test_reject_bad_lists(self):
        for values in ([0, 0], [-1], [6], [], [True], list(range(41))):
            row = copy.deepcopy(self.row)
            row["hits"]["m3"][0] = values
            with self.assertRaises(ValueError):
                pools(row, 6)
        self.row["hits"]["small"][1] = [2, 3]
        with self.assertRaises(ValueError):
            pools(self.row, 6)
