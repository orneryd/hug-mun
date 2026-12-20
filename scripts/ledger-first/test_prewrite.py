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


class AllocationTests(unittest.TestCase):
    def test_reserved_witness(self):
        from prewrite_worlds import reserve

        flags = {"a": "0", "b": "0", "c": "U", "d": "1"}
        self.assertEqual(reserve(["a", "b", "c"], flags), ["a", "b", "d"])
        self.assertEqual(reserve(["d", "c"], flags), ["d", "c"])
        self.assertEqual(reserve([], flags), ["d"])

    def test_isolated_change(self):
        from prewrite_worlds import alternatives

        a = {1: ("car", 5, 0), 2: ("van", 10, 0)}
        b = {1: ("van", 5, 0), 2: ("van", 10, 0)}
        self.assertEqual(alternatives([a, b], 1)[1:], ("car", 5, "van", 5))
        self.assertIsNone(alternatives([a, b], 2))
        b[2] = ("van", 11, 0)
        self.assertIsNone(alternatives([a, b], 1))

    def test_pack(self):
        from prewrite_pack import dual

        bank = {f"u{i}": [(0, 120, "red bicycle " * 10)] for i in range(1, 385)}
        for alt in (True, False):
            table, x, y = dual(bank, list(bank), "red bicycle", alt)
            self.assertLessEqual(x, 16000)
            self.assertLessEqual(y, 16000)
            self.assertEqual(len(table), 384)
            self.assertEqual(x + y, len(encode(bank, table)[0]))
            self.assertGreater(x + y, 31000)

    def test_unseen(self):
        from prewrite_extra import menus

        a, b, c = menus([1, 3], [4, 2], {1: 1, 2: 1, 3: 3, 4: 3})
        self.assertEqual(a, [4, 2, 1, 3])
        self.assertEqual(b, [2, 4, 1, 3])
        self.assertEqual(c, [1, 3, 2, 4])
        with self.assertRaises(ValueError):
            menus([1], [1], {1: 1})
