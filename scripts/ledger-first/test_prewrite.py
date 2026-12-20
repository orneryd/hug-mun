import unittest

from prewrite import encode, fill, retained, route
from prewrite_graph import intervals
from prewrite_reports import admit
from source_inventory import vocab
from timeline_axes import keywords


class PrewriteTests(unittest.TestCase):
    def test_boundary(self):
        self.assertEqual(
            list(intervals([2, 5, 9], [0.55, 0.54])), [(2, 9, [2, 5]), (9, 10, [9])]
        )
        group = list(intervals(list(range(2, 21, 2)), [1.0] * 9))
        self.assertEqual([r[:2] for r in group], [(2, 18), (18, 21)])
        for times, edges in (([], []), ([1, 1], [0]), ([3, 1], [0]), ([1, 3], [])):
            with self.assertRaises(ValueError):
                list(intervals(times, edges))

    def test_order(self):
        self.assertEqual(
            route([4, 3, 2, 6], {4: 3, 3: 3, 2: 1, 6: 5}), [3, 1, 5, 4, 2, 6]
        )
        pool = route(list(range(192)), {x: x + 200 for x in range(192)})
        self.assertEqual(pool, list(range(200, 392)))

    def test_preserve(self):
        bank = {
            "u1": [[1, 9, "red bike"], [10, 15, "moved"]],
            "u2": [[0, 8, "repaired"]],
        }
        first = [["u1", 0, 4, 8]]
        _, idf = vocab(bank)
        rows, cost = fill(bank, first, ["u2", "u1"], keywords("red bike"), idf)
        self.assertTrue(retained(first, rows))
        self.assertEqual(rows, [["u1", 0, 0, 8], ["u1", 1, 0, 5], ["u2", 0, 0, 8]])
        text, view = encode(bank, rows)
        self.assertEqual(len(text), len(encode(bank, first)[0]) + cost)
        self.assertEqual(view["u1"][0], (1, 9, "red bike"))
        self.assertFalse(retained(first, [["u1", 0, 5, 8]]))
        self.assertFalse(retained(first, first * 2))
        with self.assertRaises(ValueError):
            fill(bank, first, ["u1", "u1"], set(), idf)
        with self.assertRaises(AssertionError):
            encode(bank, first * 2)

    def test_full(self):
        bank = {"u1": [[0, 15997, "x" * 15997]], "u2": [[0, 1, "a"]]}
        rows, cost = fill(bank, [], ["u1", "u2"], set(), {})
        self.assertEqual(cost, 16000)
        self.assertEqual(rows, [["u1", 0, 0, 15997]])
        self.assertEqual(encode(bank, rows)[0], "0 " + "x" * 15997 + "\n")

    def test_offer(self):
        bank = {i: [[0, 3, "car"]] for i in range(1, 5)}
        ordered = [[i, 0, 3, "car"] for i in (3, 1, 2)]
        self.assertEqual([x[0] for x in admit(ordered, {1, 4}, bank)], [1, 4, 3])
        self.assertEqual(admit(ordered, set(), bank), ordered)
        self.assertEqual(admit([], {4}, bank), [[4, 0, 3, "car"]])
        self.assertEqual(admit([], set(), {}), [])
