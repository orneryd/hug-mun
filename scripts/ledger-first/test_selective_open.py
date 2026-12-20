import unittest
from itertools import product

from selective_open import METHODS, allocate, choose, lines, priorities, render
from selective_open_graph import unpack_packet
from selective_open_pick import select
from selective_open_trace import supports
from selective_open_witness import witnesses


class SelectiveOpenTests(unittest.TestCase):
    def test_visibility(self):
        text = "rain\nafter\rwind"
        bank = {"u999": [[17, 17 + len(text), text]], "u4": [[0, 2, "ok"]]}
        ptr = {"u999": [[0, 3, 8]], "u4": [[0, 0, 2]]}
        packet, meta = allocate(bank, ptr, "rain", {}, "x", 192)
        self.assertEqual(
            packet["open"], {"clip": [], "cheap": [0], "terms": [0], "uncertain": [0]}
        )
        self.assertEqual(
            unpack_packet(bank, packet, "clip")[1]["u999"], [(20, 25, text[3:8])]
        )
        for m in meta[1:]:
            cost, result = unpack_packet(bank, packet, m["method"])
            self.assertEqual(result["u999"], [(17, 17 + len(text), text)])
            self.assertEqual(result["u4"], [(0, 2, "ok")])
            self.assertEqual(cost, len(text) + 2 + 6)
            self.assertEqual(cost, m["chars"])
        with self.assertRaises(AssertionError):
            render(bank, lines(ptr), {2})
        with self.assertRaises(AssertionError):
            render(bank, lines(ptr), {1})
        packet["open"]["terms"] = [0, 0]
        with self.assertRaises(AssertionError):
            unpack_packet(bank, packet, "terms")

    def test_tiers(self):
        a, b, c = [1, 0, 4], [2, 0, 3], [3, 1, 5]
        case = {"order": [1, 0], "options": [[a, b], [c]]}
        self.assertEqual(
            priorities(case, "XA"), {("u1", 0): 1, ("u2", 0): 1, ("u3", 1): 0}
        )
        self.assertEqual(set(priorities(case, "AB").values()), {0, 1})
        self.assertEqual(set(priorities(case, "!").values()), {0})
        opts = [(0, 8, 8, 0), (1, 2, 0, 2), (2, 4, 2, 1), (3, 4, 1, 0)]
        self.assertEqual(choose(opts, "terms", 6), [1, 2])
        self.assertEqual(choose(opts, "uncertain", 6), [1, 3])
        self.assertEqual(choose(opts, "cheap", 6), [1, 2])

    def test_exhaustive_small_budgets(self):
        for costs in product(range(1, 5), repeat=3):
            opts = [(i, c, i, 2 - i) for i, c in enumerate(costs)]
            for cap in range(14):
                for method in METHODS:
                    chosen = choose(opts, method, cap)
                    self.assertEqual(sorted(set(chosen)), chosen)
                    used = sum(costs[i] for i in chosen)
                    self.assertLessEqual(used, cap)
                    if method != "clip":
                        self.assertTrue(
                            all(
                                c > cap - used
                                for i, c in enumerate(costs)
                                if i not in chosen
                            )
                        )

    def test_alias_range(self):
        bank = {f"u{i}": [(0, 1, "x")] for i in range(1, 38)}
        ptr = {k: [[0, 0, 1]] for k in bank}
        size, material = render(bank, lines(ptr), set())
        self.assertEqual(size, 36 * 4 + 5)
        self.assertEqual(len(material), 37)
        with self.assertRaises(AssertionError):
            render({"u1": [(0, 15998, "x" * 15998)]}, [("u1", 0, 0, 15998)], set())

    def test_multi_report(self):
        words = {"orange", "river"}
        group = [["u1", "u2"]]
        self.assertFalse(supports(group, words, {"u1": [words]}))
        self.assertTrue(supports(group, words, {"u1": [words], "u2": [words]}))
        self.assertFalse(
            supports(group, words, {"u1": [words], "u2": [words]}, {"orange"})
        )
        self.assertFalse(supports([[]], words, {}))

    def test_select_only_visible(self):
        material = {"u4": [(11, 23, "orange river")], "u6": [(0, 12, "purple trail")]}
        picks = select(material, ["orange river", "purple trail", "empty"])
        self.assertEqual(picks, [[[4, 0]], [[6, 0]], []])
        groups = [[["u4"]], [["u6"]]]
        ref = ["orange river", "purple trail"]
        a, b = witnesses(material, picks, groups, ref, ["other"], "100100")
        self.assertEqual((a["best"], a["linked"], b["linked"]), (2, 2, 2))
        reverse = [picks[1], picks[0], []]
        a, _ = witnesses(material, reverse, groups, ref, ["other"], "100100")
        self.assertEqual((a["best"], a["linked"]), (2, 0))
