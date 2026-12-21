import unittest

import numpy as np

from build_links import groups
from extend import variants
from rank_hops import associations, orders, postings
from reports import choices
from split_reports import clock_cue, partition


class Hops(unittest.TestCase):
    def test_namesake(self):
        text = ["Sam broke it", "Sue saw Sam", "Sam paid", "She called"]
        rows = [{"id": str(i), "text": x} for i, x in enumerate(text)]
        who = [[0, 3], [0, 3], [0, 3], [0, 3]]
        names = {str(i): [] for i in range(4)}
        spans = {
            str(i): [
                [
                    0,
                    len(x),
                    4,
                    x.find(" ", 4) if x.find(" ", 4) > 0 else len(x),
                    x.split()[1],
                    who[i],
                    [8, 11] if i == 1 else [],
                    [],
                ]
            ]
            for i, x in enumerate(text)
        }
        keys = groups(rows, spans, names)
        self.assertEqual([(g["role"], g["form"]) for g in keys], [("actor", "sam")])
        self.assertEqual([i["id"] for i in keys[0]["items"]], ["0", "2"])
        lookup = postings(keys, [["0", "2"]], {str(i): i for i in range(4)})
        ranked, r = orders(np.arange(4), lookup, [0, 0, 2, 2], False)
        self.assertEqual(set(r["change"]), {0, 2})
        self.assertIsNone(r["decision"])
        self.assertTrue(np.array_equal(ranked["walk"], ranked["mention"]))

    def test_action(self):
        l = {0: [(1, {0: {"ride"}, 2: {"pay"}, 3: set(), 4: {"ride", "pay"}})]}
        a, b = associations([0], l)
        self.assertEqual(set(a), {2, 3, 4})
        self.assertEqual(set(b), {2})

    def test_append(self):
        w = np.arange(140)
        m = w.copy()
        m[24], m[110] = 110, 24
        o = variants(w, m, {})
        self.assertEqual(o["append"].tolist(), [*range(96), 110])
        self.assertEqual(
            o["next24"].tolist(), [*range(96), 110, *range(96, 110), *range(111, 120)]
        )

    def test_two_axes(self):
        worlds = [(("v", 5), ("v", 7)), (("v", 6), ("w", 8))]
        g = choices(worlds, True, True, -1)
        self.assertEqual(g["possible"], {1})
        self.assertEqual(g["necessary"], set())
        g = choices(worlds[:1], False, False, -1)
        self.assertEqual((g["necessary"], g["receipt"]), ({1}, {-1}))
        self.assertFalse(choices([(("x", 7), ("x", 7))], True, True, 1)["necessary"])

    def test_unbound(self):
        self.assertEqual(clock_cue("Two minutes ago"), "relative")
        self.assertEqual(clock_cue("At 9:05."), "clock")
        self.assertEqual(clock_cue("At a later point."), "unbound")
        row = {
            "source": "a",
            "stage": "arrival",
            "options": {"b": {"possible": [1], "necessary": [1]}},
        }
        split = partition(row, {"a": "clock", "b": "unbound"})
        self.assertEqual(split["conditional"], [])
        self.assertEqual(split["no_clock"], [["b", [1]]])

    def test_distant_lead(self):
        from continuation import more

        w = np.arange(400)
        options = more(w, w[::-1], {"311": [0.4, -2, -4]})
        for order in options.values():
            self.assertEqual(order[:96], list(range(96)))
            self.assertEqual(len(set(order)), 120)
        self.assertEqual(options["link"][96], 311)
        self.assertEqual(options["dense_filter"][96], 311)
        self.assertNotIn(311, options["dense"])

    def test_partition_exhaustive(self):
        from itertools import product

        worlds = [
            (("v", 2), ("v", 1)),
            (("v", 2), ("v", 2)),
            (("v", 2), ("v", 3)),
            (("v", 2), ("w", 1)),
        ]
        for codes in product(range(4), repeat=3):
            signs = [(-1, 0, 1, 0)[i] for i in codes]
            fields = choices([worlds[i] for i in codes], True, True, 1)
            self.assertEqual(fields["possible"], set(signs) - {0})
            expected = {signs[0]} if signs[0] and len(set(signs)) == 1 else set()
            self.assertEqual(fields["necessary"], expected)
