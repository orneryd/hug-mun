import unittest

import numpy as np
from discover import neighbors, prepare
from packet import apply, update
from prior_score import directed, pair_hit


class Prior(unittest.TestCase):
    def test_side_and_words(self):
        scores = np.array([0.5, 0.9, 0.8, 1, 0.99])
        words = [{"repair"}, {"23"}, {"repair"}, {"repair", "23"}, {"repair"}]
        self.assertEqual(neighbors(3, scores, words.__getitem__), [2, 0])
        self.assertEqual(neighbors(3, scores, words.__getitem__, True), [4])
        self.assertEqual(neighbors(0, scores, words.__getitem__), [])

    def test_cutoff_and_orientation(self):
        docs = {f"u{i}": (i, 0, "bicycle repair") for i in range(1, 4)}
        blind = [{"ranks": ["u2"], "question": "bike"}]
        a = np.ones((4, 1))
        self.assertEqual(next(prepare(docs, blind, a))["Links"], [["u2", "u1"]])
        self.assertEqual(
            next(prepare(docs, blind, a, True))["Links"], [["u2", "u1"], ["u3", "u2"]]
        )

    def test_report_order(self):
        groups = [{"u1"}, {"u2"}]
        self.assertTrue(pair_hit(["u1", "u2"], groups))
        self.assertFalse(directed([["u1", "u2"]], groups))
        self.assertTrue(directed([["u2", "u1"]], groups))

    def test_protect_single_source(self):
        bank = {"u1": [(0, 31990, "x" * 31990)], "u2": [(0, 15, "bicycle repairs")]}
        rows = [["u1", 0, 0, 31990]]
        self.assertEqual(update(rows, bank, "bicycle", ["u2"]), ([], []))
        bank["u1"] = [(0, 31900, "x" * 31900), (31900, 31990, "y" * 90)]
        rows = [["u1", 0, 0, 31900], ["u1", 1, 0, 90]]
        changed = apply(rows, update(rows, bank, "bicycle", ["u2"]))
        self.assertEqual({r[0] for r in changed}, {"u1", "u2"})
        self.assertEqual(len(changed), 2)
