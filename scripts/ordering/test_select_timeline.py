import unittest
from select_timeline import candidates, fit


class TestSelection(unittest.TestCase):
    def test_fit(self):
        self.assertEqual(fit([3, 1, 1, 0, 2], [8, 3, 1, 2], 6), [1, 2, 3])
        self.assertEqual(fit([0], [1], 0), [])
        for ids, costs, budget in [([0], [0], 1), ([-1], [3], 9), ([1], [1], 1), ([], [], -1)]:
            with self.assertRaises(ValueError):
                fit(ids, costs, budget)

    def test_sections_and_order(self):
        ranks = [2, 5, 3, 0]
        plans = candidates([1]*6, [3, 3], ranks, 4)
        self.assertEqual(plans["early_ranked"], [0, 1, 2, 5])
        self.assertEqual(plans["section_2"], [0, 2, 3, 5])
        self.assertEqual(plans["openers"], [0, 1, 3, 4])
        self.assertEqual(plans["best_session"], [0, 1, 2, 3])
        self.assertEqual(ranks, [2, 5, 3, 0])
        for pos in plans.values():
            self.assertEqual(len(pos), 4)
            self.assertEqual(pos, sorted(set(pos)))

    def test_early_rounds(self):
        # A high-ranked late hit comes before the second opener.
        plans = candidates([1]*24, [12, 12], [23, 0, 20], 5)
        self.assertEqual(plans["early_rounds"], [0, 1, 12, 20, 23])
        # Stop sampling after ten rounds and fill in transcript order.
        picked = candidates([1]*24, [12, 12], [], 22)["early_rounds"]
        self.assertEqual(picked, list(range(22)))
        short = candidates([1]*5, [1, 4], [4], 4)
        self.assertEqual(short["early_rounds"], [0, 1, 2, 4])

    def test_missing_hits_and_partition(self):
        self.assertEqual(candidates([1]*6, [1, 2, 3], [5], 3)["section_2"], [0, 1, 5])
        self.assertEqual(candidates([1]*6, [3, 3], [], 4)["section_2"], [0, 1, 3, 4])
        for parts, ranks in [([1], []), ([0, 2], []), ([2], [1, 1]), ([2], [2])]:
            with self.assertRaises(ValueError):
                candidates([4, 5], parts, ranks)


if __name__ == "__main__":
    unittest.main()
