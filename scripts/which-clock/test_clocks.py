import unittest
from itertools import product

from anchor import diversify, options
from clock_audit import direction, witnesses
from graph import verdict
from incident import invariant
from locate import choose
from review import unblind
from settle import difference_sets, minimal


class Clocks(unittest.TestCase):
    def test_bounds(self):
        for lo in range(-4, 5):
            for hi in range(lo, 5):
                signs = {str((i > 0) - (i < 0)) for i in range(lo, hi + 1)}
                self.assertEqual(
                    verdict(lo, hi), next(iter(signs)) if len(signs) == 1 else "U"
                )
        with self.assertRaises(ValueError):
            verdict(2, 1)

    def test_shared_history(self):
        rows = [{"a": ("v1", 0), "b": ("v2", 1)}, {"a": ("v3", 4), "b": ("v2", 5)}]
        self.assertEqual(invariant(rows, "a", "b"), "-1")
        self.assertEqual(verdict(-5, 3), "U")
        with self.assertRaises(ValueError):
            invariant([], "a", "b")

    def test_direction(self):
        for a, b in product([set(), {1}, {2}, {1, 3}, {2, 3}], repeat=2):
            d = direction(a, b)
            f = any(i < j for i in a for j in b)
            r = any(i > j for i in a for j in b)
            self.assertEqual(d in ("both", "forward"), f)
            self.assertEqual(d in ("both", "reverse"), r)
            self.assertEqual(d == "missing", not a or not b)

    def test_grouping(self):
        view = {
            "u1": [(0, 7, "bicycle"), (8, 15, "repairs")],
            "u2": [(0, 7, "repairs")],
        }
        self.assertEqual(list(witnesses(view, ["bicycle repairs"], False)), [set()])
        self.assertEqual(list(witnesses(view, ["bicycle repairs"], True)), [{1}])

    def test_votes(self):
        key = {"positions": [9, 3, 1], "flip": 1}
        v = {"a": "1", "b": "2", "possible_a": "3", "possible_b": ""}
        self.assertEqual(unblind(v, key), ("forward", "forward"))
        self.assertEqual(unblind(v, key, True), ("both", "reverse"))

    def test_anchors(self):
        x = {"bicycl", "repair", "shop"}
        self.assertEqual(
            choose({1: [x - {"shop"}], 3: [x], 7: [x]}, "bicycle repairs shop"),
            {"first": 1, "best": 3, "last": 7},
        )
        bank = {
            "u1": [[0, 7, "bicycle"], [0, 7, "repairs"]],
            "u3": [[0, 4, "shop"], [0, 5, "truck"]],
        }
        raw = options(
            bank, [["u1", 0, 0, 7], ["u1", 1, 0, 7], ["u3", 0, 0, 4], ["u3", 1, 1, 5]]
        )
        for rows in diversify(raw, x, {"u1": 1, "u3": 0}):
            self.assertEqual([r[0] for r in rows], ["u1", "u3"])

    def test_readings(self):
        x = list(product([0, 1], repeat=3))
        d = difference_sets(x, [a + b for a, b, _ in x])
        self.assertEqual(minimal(range(3), d), [(0, 1)])
        self.assertEqual(minimal(range(3), [set()]), [])
        self.assertEqual(minimal(range(3), []), [()])
        self.assertEqual(minimal(range(3), [{0, 2}, {1, 2}]), [(2,)])
