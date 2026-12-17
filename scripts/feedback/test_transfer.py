"""Synthetic source isolation, budget and ranking checks."""

import unittest

from transfer import MODELS, budget, merge, select


class TestTransfer(unittest.TestCase):
    def setUp(self):
        self.row = {
            "hits": {
                m: [
                    list(range(40)),
                    list(range(40, 80)),
                    list(range(80 + 40 * i, 120 + 40 * i)),
                    list(range(240 + 40 * i, 280 + 40 * i)),
                ]
                for i, m in enumerate(MODELS)
            },
            "order": [],
        }

    def test_costs(self):
        self.assertEqual(budget("m3", "mini", 35), (4, 120))
        self.assertEqual(budget("m3", "mini", 40), (4, 125))
        self.assertEqual(budget("m3", "mini", "shared"), (3, 120))
        self.assertEqual(budget("m3", "m3", 35), (3, 115))
        self.assertEqual(budget("m3", "m3", 40), (3, 120))

    def test_channels(self):
        old, arms = merge(self.row, 400)
        self.assertEqual(old, 120)
        self.assertEqual(len(arms), 32)
        self.assertEqual({len(a) for a in arms.values()}, {115})
        mixed = arms["m3", "mini", 35]
        self.assertEqual(mixed[:6], [0, 240, 160, 1, 241, 161])
        self.assertEqual(mixed.count(194), 1)
        self.assertNotIn(195, mixed)
        self.assertNotIn(80, mixed)
        _, arms = merge(self.row, 400, True)
        self.assertEqual(len(arms), 6)
        self.assertEqual(arms["m3", "mini", "shared"][:3], [0, 240, 80])
        self.assertEqual(arms["m3", "mini", 40][:3], [0, 240, 160])

    def test_overlap_and_bad_inputs(self):
        self.row["hits"]["mini"][3] = list(range(40))
        _, arms = merge(self.row, 400)
        self.assertEqual({len(a) for a in arms.values()}, {75})
        with self.assertRaises(ValueError):
            merge(self.row, 100)
        self.row["hits"]["mini"][2].pop()
        with self.assertRaises(ValueError):
            merge(self.row, 400)

    def test_packing_and_score_order(self):
        f = {"costs": [10000] * 400, "lengths": [40] * 10}
        _, arms = merge(self.row, 400)
        order = sorted(set().union(*arms.values()))
        _, plans = select(self.row, f, order)
        self.assertEqual(plans["m3", "mini", 35]["ranked"], [0, 1])
        self.assertEqual(plans["m3", "mini", 35]["packed"], [0, 40])
        self.assertNotIn(40, plans["m3", "mini", 35]["matched"])
        for invalid in [order[1:], order + [0]]:
            with self.assertRaises(ValueError):
                select(self.row, f, invalid)
        self.row["order"] = [1, 0]
        with self.assertRaises(ValueError):
            select(self.row, f, order)
