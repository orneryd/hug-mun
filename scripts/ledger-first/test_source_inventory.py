import unittest

from inventory_gap import locate, loss
from inventory_more import compete
from inventory_reports import choose
from repeated_pack import offers
from source_inventory import (
    adjacent,
    arrangement,
    check,
    fuse,
    lexical,
    order,
    split_terms,
    strongest,
    vocab,
)


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.bank = {
            "u1": [[0, 8, "red bike"], [10, 15, "chain"]],
            "u10": [[0, 5, "other"]],
            "u2": [[0, 4, "bike"]],
        }

    def test_strongest(self):
        rows = split_terms(self.bank)
        scores = strongest(rows[0][0], rows + [[]], {"red": 1, "bike": 2})
        self.assertEqual(scores, [3 / 10**0.5, 0, 2 / 3, 0])
        self.assertEqual(strongest(set(), rows, {}), [0, 0, 0])

    def test_loss(self):
        rows = [("u1", 0, 0, 3)]
        for target, expected in [("u1", "clip"), ("u2", "message")]:
            self.assertEqual(
                loss(self.bank, rows, [[[target]]], ["red bike"]), [expected]
            )
        self.assertEqual(
            loss(self.bank, [("u1", 1, 0, 5)], [[["u1"]]], ["red bike"]), ["statement"]
        )
        self.assertEqual(
            loss(self.bank, rows, [[["u1", "u2"]]], ["red bike"]), ["message"]
        )

    def test_adjacency(self):
        self.assertEqual(adjacent([], []), [])
        self.assertEqual(adjacent([9, 0, 0], [0.55, 0.55]), [9, 4.5, 0])
        self.assertEqual(adjacent([9, 0, 7], [0.54, 0.55]), [9, 3.5, 7])
        self.assertEqual(adjacent([9, 1, 7], [0.55, 0.55]), [9.5, 5.5, 7.5])
        with self.assertRaises(ValueError):
            adjacent([1, 3], [])

    def test_order(self):
        terms, idf = vocab(self.bank)
        scores = lexical("bike", terms.values(), idf)
        self.assertGreater(scores[2], scores[0])
        self.assertEqual(scores[1], 0)
        self.assertEqual(order(list(self.bank), ["u10"], scores), ["u10", "u2", "u1"])
        self.assertEqual(order(list(self.bank), [], [0, 0, 0]), list(self.bank))
        with self.assertRaises(AssertionError):
            order(list(self.bank), ["u8"], scores)
        self.assertEqual(len(order(list(range(500)), [499], list(range(500)))), 192)

    def test_fuse(self):
        scores = fuse([0.5, 1, 0], [0, 1, 2])
        self.assertEqual(scores, [1 / 62, 1 / 61 + 1 / 62, 1 / 63 + 1 / 61])
        self.assertEqual(fuse([], []), [])

    def test_sorted_cost(self):
        rows = [("u10", 0, 0, 3), ("u2", 0, 0, 4), ("u1", 1, 0, 5), ("u1", 0, 0, 8)]
        cost, spans = check(self.bank, arrangement(rows))
        self.assertEqual(cost, 32)
        self.assertEqual(spans, [[1, 0, 8], [1, 10, 15], [2, 0, 4], [10, 0, 3]])
        with self.assertRaises(AssertionError):
            check(self.bank, rows)
        with self.assertRaises(AssertionError):
            check(self.bank, [rows[0], rows[0]])

    def test_compete(self):
        proposed = offers(self.bank, list(self.bank), ["red bike"])
        with self.assertRaises(ValueError):
            compete(self.bank, *proposed, limit=6)
        rows = compete(self.bank, *proposed, limit=26)
        self.assertEqual({r[0] for r in rows}, set(self.bank))
        self.assertEqual(check(self.bank, rows)[0], 26)
        self.assertEqual(check(self.bank, compete(self.bank, *proposed))[0], 34)

    def test_filter_first(self):
        ids = ["first", "second", "third"]
        flags = dict(zip(ids, ["0", "U", "1"]))
        self.assertEqual(choose([3, 2, 1], ids, flags), "first")
        self.assertEqual(choose([3, 2, 1], ids, flags, True), "third")
        self.assertEqual(choose([3, 2, 0], ids, flags, True), "")
        self.assertEqual(choose([], [], {}, True), "")

    def test_citation_index(self):
        self.assertEqual(locate(self.bank, [], ["red bike"]), [""])
        self.assertEqual(locate(self.bank, [[["u1"]]], ["red bike"]), [1])
        self.assertEqual(locate(self.bank, [[["u2"]]], ["red bike"]), [0])
        self.assertEqual(locate(self.bank, [[["u2", "u1"]]], ["red bike"]), [0])
        self.assertEqual(locate(self.bank, [[["u2"], ["u1"]]], ["red bike"]), [1])

    def test_offset_collision(self):
        with self.assertRaises(AssertionError):
            check(self.bank, [("u1", 0, 0, 4), ("u1", 0, 3, 7)])
        self.assertEqual(check(self.bank, [("u1", 0, 0, 4), ("u1", 0, 4, 8)])[0], 14)
