import itertools
import unittest

import numpy as np

from all_starts import leads
from allocate import assign
from bounded import constrain
from follow import choices, extend, gaps


class TestFollow(unittest.TestCase):
    def test_alternation(self):
        self.assertEqual(
            extend([7], [1, 2, 3, 4, 5], [7, 4, 2, 1], 5, True), [7, 1, 4, 2, 3, 5]
        )
        self.assertEqual(
            extend([7], [1, 2, 3, 4, 5], [7, 4, 2, 1], 2, False), [7, 4, 2]
        )

    def test_overlapping_queues(self):
        for q in itertools.permutations(range(4)):
            for n in range(5):
                for mix in (True, False):
                    got = extend([1], q, [2, 1, 4, 4, 3], n, mix)
                    self.assertEqual(got[0], 1)
                    self.assertEqual(len(set(got)), len(got))
                    self.assertEqual(len(got), 1 + n)
                    self.assertTrue(set(got) <= set(range(5)))

    def test_conditional(self):
        reasons = gaps({"when", "money"}, {"when"}, {"due"}, {"completed"}, True, True)
        self.assertEqual(reasons, ["kind", "role", "challenge", "siblings"])
        self.assertFalse(gaps(set(), set(), set(), set(), False, False))
        rest = [21, 23, 25]
        self.assertEqual(choices([1], rest, [], [], 2, False)["conditional"], [1])
        self.assertEqual(
            choices([1], rest, [], [], 2, True)["conditional"], [1, 21, 23]
        )
        self.assertEqual(rest, [21, 23, 25])

    def test_empty_edges(self):
        class Graph:
            def neighbors(self, i):
                return [(i, 4), (100, 2), (100, 3)] if i == 0 else []

        weights, c = leads(Graph(), [0, 1], {0: 0, 1: 1, 100: 100})
        self.assertEqual(c, 1)
        self.assertEqual(dict(weights), {100: 1 / 16})

    def test_allocation(self):
        for n in (12, 96, 98, 132, 510):
            for cap in (96, 100, 120, 384):
                for weights in ((4, 1, 1), (1, 4, 4), (1, 1, 1)):
                    counts = assign(n, cap, weights)
                    self.assertEqual(sum(counts), len(weights) * min(n, cap))
                    self.assertGreaterEqual(min(counts), min(n, 96))
                    self.assertLessEqual(max(counts), n)
        with self.assertRaises(ValueError):
            assign(100, 92, [1])
        with self.assertRaises(ValueError):
            assign(100, 96, [0, 4])

    def test_cost(self):
        for n in (40, 130, 200, 500, 1500):
            for cap in (120, 192, 384, 768):
                for weights in ([4, 1, 1], [1, 1, 4]):
                    t = min(n, cap)
                    costs = np.array(
                        [[k * j for j in range(n + 1)] for k in (10, 3, 1)]
                    )
                    sizes = constrain(costs, cap, weights)
                    self.assertLessEqual(
                        sum(costs[i, p] for i, p in enumerate(sizes)), costs[:, t].sum()
                    )
                    self.assertLessEqual(sum(sizes), 3 * t)
                    self.assertTrue(all((x == n) == (n <= cap) for x in sizes))
                    self.assertTrue(min(sizes) >= min(n, 96))
                    self.assertLessEqual(max(sizes), max(t, n * 3 // 4))

    def test_cost_with_expensive_next_item(self):
        costs = np.array([list(range(97)) + [100000] * (200 - 96), list(range(201))])
        # Make the expensive item appear immediately beyond the ordinary depth.
        costs[0, :121] = np.arange(121)
        result = constrain(costs, 120, [4, 1])
        self.assertEqual(result, [120, 120])
