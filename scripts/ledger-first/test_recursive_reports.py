"""Feedback cannot change evidence authority. Check ranking and identity boundaries."""

import unittest
from itertools import product

import numpy as np
from recursive_fragments import extract, narrow, tokens
from recursive_reconcile import reconcile
from recursive_reports import Index, fuse, variants
from span_read import select


class Recursive(unittest.TestCase):
    def test_capacity_and_protected_prefix(self):
        bank = {
            f"u{i}": [[0, 4, "bike" if i < 5 or i == 240 else "item", "O", False, []]]
            for i in range(250)
        }
        vec = np.zeros((250, 2))
        vec[:24, 0] = 1
        vec[240, 0] = 1
        index = Index(bank, vec)
        initial = list(bank)[:24]
        pools = index.pools(initial, np.arange(250, 0, -1))
        for ids in pools.values():
            self.assertEqual(len(set(ids)), 192)
            self.assertEqual(ids[:24], initial)
        self.assertNotIn("u240", pools["reserve"])
        self.assertIn("u240", pools["recursive"])
        self.assertIn("u240", pools["terms"])

    def test_neighborhood_bounds(self):
        index = Index({str(i): [] for i in range(12)}, np.eye(12))
        words, near, center = index.feedback([0])
        self.assertEqual(words.tolist(), [])
        self.assertEqual(near.tolist(), [1, 2, 3, 4, 5])
        self.assertEqual(center.tolist(), [0])
        self.assertEqual(index.feedback([11])[1].tolist(), [10, 9, 8, 7, 6])

    def test_fusion_ties_and_zero(self):
        self.assertEqual(
            fuse([np.array([1, 0]), np.array([0, 1])], 3).tolist(), [0, 1, 2]
        )

    def test_reserve_and_scope(self):
        bank = {
            "u1": [[0, 5, "Bike.", "O", False, []]],
            "u2": [[0, 15, "March 11, 2025.", "O", False, [[2025, 3, 11]]]],
        }
        docs = {k: (i, "", v[0][2], "") for i, (k, v) in enumerate(bank.items(), 1)}
        keys = list(bank)
        from reader import digest

        base = {
            arm: [len(body), digest(body), ptr]
            for arm, body, ptr in select(bank, docs, "Bike", keys, keys)
        }
        trial, _ = variants(
            Index(bank, np.eye(2)), bank, "Bike", keys, np.array([1, 0]), base
        )
        self.assertTrue(all(row[2]["u2"] == [0] for row in trial.values()))
        self.assertEqual(bank["u1"][0][5], [])
        with self.assertRaises(KeyError):
            Index(bank, np.eye(2)).pools(["u3"], np.array([1, 0]))

    def test_identifier_positions(self):
        self.assertEqual(
            list(tokens("Second symbol B, last symbol 1.", 4)), [(1, "B"), (3, "1")]
        )
        self.assertEqual(list(tokens("Last three digits 904.", 7)), [(4, "904")])
        self.assertEqual(list(tokens("Plate starts with AZ.", 5)), [(0, "AZ")])
        self.assertEqual(list(tokens("First three A9.", 5)), [])
        self.assertEqual(list(tokens("Two minutes after it ended.", 5)), [])

    def test_qualifier_and_conflict(self):
        def span(s):
            return [0, len(s), s, "O", False, []]

        a = span("Last two 70.")
        b = span("The glare was bad.")
        c = span("Last symbol 5.")
        self.assertEqual(extract([a, b], 5), ({3: "7", 4: "0"}, True, False))
        self.assertTrue(extract([a, c], 5)[2])
        self.assertEqual(
            extract([span("Last two looked like 32.")], 5),
            ({3: "3", 4: "2"}, True, False),
        )

    def test_only_narrow(self):
        pool = [2, 3]
        registry = {1: "AQ43", 2: "ER43", 3: "PL42"}
        self.assertEqual(
            narrow(pool, registry, {2: "4", 3: "3"}, False, False), ([2], "accepted")
        )
        self.assertEqual(
            narrow(pool, registry, {3: "3"}, False, False), (pool, "ambiguous")
        )
        self.assertEqual(
            narrow(pool, registry, {2: "4", 3: "3"}, True, False), (pool, "ambiguous")
        )
        self.assertEqual(narrow(pool, registry, {}, False, True), ([], "conflict"))
        self.assertEqual(
            narrow([], registry, {1: "R", 2: "4"}, False, False), ([], "unknown")
        )

    def test_merge(self):
        for a, b in product([None, 0, 4, 6], repeat=2):
            x = reconcile(a, b)
            self.assertEqual(x, reconcile(b, a))
            if a is not None and b is not None and a != b:
                self.assertIsNone(x)
            else:
                self.assertEqual(x, b if a is None else a)
