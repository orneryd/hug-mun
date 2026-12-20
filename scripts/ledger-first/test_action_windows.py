import unittest
from itertools import combinations

import numpy as np
from action_windows import pack, rank, support
from action_windows_graph import blocks
from action_windows_revision import mask
from action_windows_tracks import consensus, domains, summarize, worlds
from span_read import bag


class TestActionWindows(unittest.TestCase):
    def test_half_open(self):
        for size in range(1, 65):
            groups = blocks(size)
            for i in range(size):
                hits = [lane for lo, hi, lane in groups if lo <= i < hi]
                self.assertEqual(len(set(hits)), len(hits))
                self.assertEqual(len(hits), 1 if i < 4 else 2)

    def test_neighbor_excludes_self(self):
        self.assertEqual(support([3], [[0]]), [0])
        self.assertEqual(support([10, 2, 3, 5], [[0, 1, 2], [2, 3]]), [2.5, 6.5, 6, 3])

    def test_same_text_distinct_times(self):
        keys = ["u1", "u5"]
        text = "I replaced the chain."
        bank = {k: [[0, len(text), text, "O", False, []]] for k in keys}
        idf = dict.fromkeys(bag(text), 1)
        _, ptr = pack(bank, keys, "chain", idf, idf, True)
        self.assertEqual(list(ptr), keys)
        self.assertEqual(ptr["u1"], ptr["u5"])

    def test_anchors_kept(self):
        for _, keys in rank(
            ["a", "b", "c"], ["c"], [3, 1, 0], np.array([0.9, 0.8, 0.2]), [[0, 1, 2]]
        ):
            self.assertEqual(keys, ["c", "a", "b"])


class TestTravel(unittest.TestCase):
    def test_receipt_before_new_anchor(self):
        items = {1: {"pattern": "?", "place": "C", "lo": 2, "hi": 5, "received": 5}}
        tracks = [("v", "A", "B", 0, 0), ("v", "A", "D", 6, 9)]
        roads = {("C", "B"): 2, ("C", "D"): 3}
        self.assertEqual(
            [x[1] for x in domains(items, tracks, roads, 5)[1]], [2, 3, 4, 5]
        )
        self.assertEqual([x[1] for x in domains(items, tracks, roads, 9)[1]], [2, 3])
        self.assertFalse(domains(items, tracks, roads, 4))

    def test_tied_repairs(self):
        pool = {j: [("a", j, 0), ("b", j, 1)] for j in (1, 2)}
        bad = {(1, 2, 1, 2), (2, 1, 2, 1)}
        self.assertEqual(list(worlds(pool, bad, 0)), [])
        cap, count, opts, orders = summarize(pool, bad, 0)
        self.assertEqual((cap, count), (1, 2))
        self.assertEqual(orders[1, 2], {-1})
        self.assertEqual(consensus({v for v, t, c in opts[1]}), "U")
        self.assertEqual(consensus(set()), "U")
        self.assertEqual(summarize({1: []}, bad, 0), (None, 0, {}, {}))

    def test_oracle_by_cartesian_product(self):
        from itertools import product

        pool = {i: [("a", i, 0), ("b", i + 1, 1), ("a", i + 2, 0)] for i in range(4)}
        bad = {
            (i, j, t, u)
            for i, j in combinations(pool, 2)
            for t in range(7)
            for u in range(7)
            if abs(t - u) < 2
        }
        for budget in range(4):
            expected = {
                p
                for p in product(*pool.values())
                if sum(x[2] for x in p) <= budget
                and not any(
                    p[i][0] == p[j][0] and abs(p[i][1] - p[j][1]) < 2
                    for i, j in combinations(pool, 2)
                )
            }
            self.assertEqual(
                {tuple(x.values()) for x in worlds(pool, bad, budget)}, expected
            )

    def test_warning(self):
        self.assertEqual(mask("Q?", "Obscured by rain."), "??")
        self.assertEqual(mask("Q?", "Clear reading."), "Q?")


class TestDiagnosis(unittest.TestCase):
    def test_order(self):
        from action_windows_audit import monotone

        mixed = [[["u4"], ["u2"]], [["u3"]], [["u3"]]]
        self.assertTrue(monotone(mixed[:2], True))
        self.assertFalse(monotone(mixed, True))
        self.assertTrue(monotone(mixed, False))
        self.assertFalse(monotone([[[]]], False))
        self.assertFalse(monotone([[["u6"]], [["u4"]]], False))

    def test_distinguish(self):
        from action_windows_audit import distinguish

        examples = [
            {"a_vehicle": "a", "a_minute": i, "b_vehicle": "b", "b_minute": 2}
            for i in (1, 3)
        ]
        zero, one = distinguish(examples)
        self.assertEqual((zero["vehicles"], zero["order"]), (1, 0))
        self.assertEqual((one["fields"], one["both"]), ("a_minute", 1))
