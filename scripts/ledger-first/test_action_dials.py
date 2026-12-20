import unittest

from action_dials import actions, reserve, rotate, search, select
from action_reach import union_rank
from action_score import report_ranks
from action_spread import distribute, share
from repeated_pack import assemble, offers
from source_inventory import check, vocab


class ActionTests(unittest.TestCase):
    def test_parts(self):
        parts = actions(
            "repair bicycle, then repair bicycle after moving boxes",
            ["bike", "repair bicycle"],
        )
        self.assertEqual(len(parts), 2)
        self.assertEqual(actions("a", []), [])

    def test_merge(self):
        self.assertEqual(rotate([[1, 2], [], [3]]), [1, 3, 2])
        seed = list(range(192))
        chosen, stream = select(seed, [[0, 300, 301], [301, 302]])
        self.assertEqual(chosen, seed[:96] + [301, 300, 302] + seed[96:189])
        self.assertEqual(stream[:96], seed[:96])
        self.assertEqual(select([2, 5], [[1, 2]])[0], [2, 5])
        self.assertEqual(select([], []), ([], []))
        for bad in ([1, 1], list(range(193))):
            with self.assertRaises(ValueError):
                select(bad, [])

    def test_links(self):
        terms = {"u1": {"a", "b"}, "u2": {"a", "b", "x"}, "u3": {"c", "d", "x"}}
        weights = dict.fromkeys("abcdx", 4)
        qs = [set("ab"), set("cd")]
        raw, linked = search(qs, terms, weights, [0, 0.55])
        self.assertEqual(raw, [["u1", "u2"], ["u3"]])
        self.assertEqual(linked, [["u2", "u1"], ["u3"]])
        self.assertEqual(search(qs, terms, weights, [0, 0.549])[1], raw)
        self.assertEqual(search(qs, terms, weights | {"x": 1}, [0, 1])[1], raw)
        self.assertEqual(
            search([set("ax")], terms, weights, [1, 1]), ([["u2"]], [["u2"]])
        )
        with self.assertRaises(ValueError):
            search(qs, terms, weights, [])

    def test_windows(self):
        bank = {
            "u1": [(0, 8, "red bike"), (9, 20, "green truck")],
            "u2": [(0, 8, "red bike")],
        }
        terms, idf = vocab(bank)
        opts = offers(bank, list(bank), ["red bike green truck"])
        selected = reserve(
            bank, set(bank), [{"green", "truck"}], [["u8", "u2", "u1"]], idf, opts
        )
        self.assertEqual(selected[0][0][2:4], (1, "u1"))
        self.assertEqual(len(assemble(bank, *selected, "value")[0]), 3)
        self.assertEqual(len(share(bank, *opts)), 3)
        small = share(bank, *opts, limit=10)
        self.assertEqual({r[0] for r in small}, set(terms))
        self.assertLessEqual(check(bank, small)[0], 10)
        with self.assertRaises(ValueError):
            share(bank, *opts, limit=7)

    def test_bands(self):
        self.assertEqual(
            distribute([[0, 1, 2, 5, 4]], list(range(24))), [[0, 2, 5, 1, 4]]
        )
        self.assertEqual(distribute([[]], []), [[]])

    def test_reports(self):
        self.assertEqual(
            union_rank(["a", "b", "c"], ["x", "c", "c", "b"]), ["c", "b", "a"]
        )
        self.assertEqual(union_rank(["a"], []), ["a"])
        self.assertEqual(union_rank([], ["a"]), [])
        target = [(0, 8, "red bike")]
        data = ({"u1": {"red", "bike"}, "u2": {"red"}}, {"red": 1, "bike": 1}, [0])
        self.assertEqual(report_ranks(target, *data), ([1, 0], [1, 0]))
        self.assertEqual(report_ranks(target, *data, distribute), ([1, 0], [1, 0]))
