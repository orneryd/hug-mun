"""Provisional joins, literal source identity and passage budgets."""

import unittest
from itertools import product

from choice_gate import encode
from choice_ingest import split
from dual_pack import ARMS, allocate, excerpts, sources
from dual_path import links, promote
from independent_search import terms


class Paths(unittest.TestCase):
    def setUp(self):
        self.bank = list(
            split(
                1,
                "Mara repaired the bicycle. Mara repaired the bicycle on March 2, 2025.",
            )
        )
        self.fields = set(terms("repaired")), set(terms("bicycle"))

    def test_hint(self):
        self.assertEqual(links(self.bank, [0], [1], *self.fields), [(0, 1)])
        self.assertIsNone(encode(self.bank, 0, "repair")[0]["tick"])
        self.assertEqual(links(self.bank, [0], [1], set(), self.fields[1]), [])
        self.assertEqual(links(self.bank, [0], [1], self.fields[0], {"engine"}), [])

    def test_repeat(self):
        for text in (
            "Mara repaired the bicycle on April 2, 2025.",
            "Correction, Mara repaired the bicycle on March 2, 2025.",
            "Mara repaired the bicycle on March 2.",
            "Mara repaired the bicycle on March 2, 2025 and April 2, 2025.",
        ):
            with self.subTest(text=text):
                bank = self.bank + list(split(2, text))
                self.assertEqual(links(bank, [0], [1, 2], *self.fields), [])

    def test_year(self):
        bank = self.bank[:1] + list(split(2, "Mara repaired the bicycle on March 2."))
        self.assertEqual(links(bank, [0], [1], *self.fields), [(0, 1)])
        self.assertEqual(encode(bank, 1, "repaired")[1], "year")

    def test_partition(self):
        for mask in product((True, False), repeat=6):
            order = [4, 7, 1, 9, 6, 0]
            keep = {i for i, b in zip(order, mask, strict=True) if b}
            self.assertEqual(
                promote(order, keep | {200}), sorted(order, key=lambda i: i not in keep)
            )

    def test_refs(self):
        idx = {1: ["u1"], 2: ["a2"], 3: ["u3", "u4"], 4: ["u5"]}
        for key, expected in [
            (None, "absent"),
            ([], "empty"),
            ([0], "missing"),
            ({"x": [], "y": [1]}, "empty"),
            ([2], "nonuser"),
            ([3], "ambiguous"),
        ]:
            self.assertEqual(sources(key, idx), (expected, set()))
        self.assertEqual(sources({"a": [1, 4], "b": [1]}, idx), ("valid", {"u1", "u5"}))

    def test_budget(self):
        self.assertEqual(allocate([80, 5, 90], True, 100), [47, 5, 48])
        docs = {i: (i, "", "x" * 800, "y" * 270) for i in range(24)}
        base, fair, user = [excerpts(docs, list(reversed(docs)), arm) for arm in ARMS]
        self.assertLess(len(base[1]), 24)
        self.assertEqual(len(fair[1]), 24)
        self.assertTrue(all(user[1][k] >= v for k, v in base[1].items()))
        self.assertEqual(user[2], 0)
        self.assertTrue(all(len(v[0]) <= 16000 for v in (base, fair, user)))
        with self.assertRaises(AssertionError):
            excerpts(docs, [1, 1], "user")
        small = {1: (1, "", "abc", "xyz")}
        self.assertEqual(len({excerpts(small, [1], arm)[0] for arm in ARMS}), 1)
