import unittest
from itertools import product

from closure import Scope
from matching import balanced, components, controls, windows


class Matching(unittest.TestCase):
    def test_isolation(self):
        sections = [list(range(6)), [6, 7, 8], [9]]
        self.assertEqual(
            windows(sections, {1, 3, 7}),
            (set(range(9)), {1, 2, 3, 7}, {0, 1, 2, 3, 4, 6, 7, 8}),
        )
        self.assertEqual(windows(sections, {5}, 16)[2], set(range(6)))
        self.assertEqual(windows(sections, {0, 4}, 0)[2], set(range(5)))
        self.assertEqual(windows(sections, set()), (set(), set(), set()))
        with self.assertRaises(ValueError):
            windows(sections, set(), -1)

    def test_groups(self):
        graph = Scope(range(7), [(0, 1), (4, 5)], {}, {1: [2], 2: [1]})
        got = list(components(graph, [[2, 3, 4]], {2}))
        self.assertEqual(got, [{0, 1, 3, 4, 5}, {6}])
        with self.assertRaises(ValueError):
            controls(graph, [], set(), {0}, {}, "k")
        with self.assertRaises(ValueError):
            controls(graph, [], {8}, {8}, {}, "k")

    def test_bytes(self):
        for d in product(range(-2, 3), repeat=5):
            pick = balanced(d)
            self.assertEqual(len(pick), len(set(pick)))
            self.assertEqual(sum(d[i] for i in pick), 0)
            self.assertTrue(all(i in pick for i, x in enumerate(d) if x == 0))
        self.assertEqual(set(balanced([-7, 3, 4])), {0, 1, 2})
        self.assertEqual(balanced([5, 6]), [])

    def test_backfill(self):
        graph = Scope(range(8), [(0, 1), (2, 3), (4, 5), (6, 7)], {}, {})
        rows = controls(
            graph, [], {0, 1}, set(range(6)), dict.fromkeys(range(8), 11), "k"
        )
        for arm in ("blind", "swapped", "byte_equal"):
            self.assertEqual(len(rows[arm]), 6)
            self.assertTrue({0, 1} <= rows[arm])
            for a in range(0, 8, 2):
                self.assertEqual(a in rows[arm], a + 1 in rows[arm])
        self.assertEqual(rows["other_only"], {0, 1, 6, 7})
        self.assertEqual(rows["topic_only"] & rows["other_only"], {0, 1})
        self.assertEqual(rows["swapped"], rows["byte_equal"])

    def test_no_pool(self):
        graph = Scope(range(4), [(0, 1), (2, 3)], {}, {})
        rows = controls(
            graph, [], set(), set(range(4)), dict.fromkeys(range(4), 1), "k"
        )
        self.assertEqual(rows["other_only"], set())
        self.assertEqual(rows["swapped"], set(range(4)))
        self.assertEqual(rows["byte_equal"], set(range(4)))

    def test_unequal_bytes(self):
        graph = Scope(range(3), [], {}, {})
        rows = controls(graph, [], {0}, {0, 1}, {0: 9, 1: 12, 2: 13}, "k")
        self.assertEqual(rows["swapped"], {0, 2})
        self.assertEqual(rows["byte_equal"], {0, 1})
