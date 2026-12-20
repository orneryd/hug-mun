"""Small exhaustive and synthetic controls. No benchmark text or labels."""

import unittest
from itertools import product

from joint_assignment import certificate, cover, forced, greedy, solve
from joint_assignment_citations import measure
from joint_assignment_fragment import optimize
from joint_assignment_graph import choices, clip, unique_minute
from joint_assignment_judge import align
from joint_assignment_pack import allocate
from operation_router_dense import restore_compact


class Joint(unittest.TestCase):
    def test_exhaustive(self):
        ids = range(3)
        all_edges = list(product(ids, repeat=2))
        all_solutions = []
        for target in product([-1, *ids], repeat=3):
            mapping = {i: k for i, k in enumerate(target) if k >= 0}
            if len(set(mapping.values())) == len(mapping):
                all_solutions.append(set(mapping.items()))
        for flags in product((False, True), repeat=9):
            w = {
                e: (i % 5) / 4
                for i, (e, keep) in enumerate(zip(all_edges, flags, strict=True))
                if keep
            }
            eligible = [x for x in all_solutions if x <= w.keys()]

            def strength(x, weights=w):
                return len(x), sum(weights[e] for e in x)

            best = max(map(strength, eligible))
            m = solve(w, ids, ids)
            self.assertEqual(strength(m.items()), best)
            necessary = set.intersection(*(x for x in eligible if len(x) == best[0]))
            checks = [certificate(w, m)]
            self.assertEqual(set(forced(w, ids, ids, m, checks).items()), necessary)
            self.assertEqual(len(checks), 1 + len(m))
            for g, (p, (l, r)) in checks:
                self.assertTrue(set(p) <= set(g))
                self.assertEqual(len(p), len(l) + len(r))
                self.assertTrue(all(i in l or j in r for i, j in g))

    def test_invalid(self):
        with self.assertRaises(AssertionError):
            cover({(0, 0)}, {})
        with self.assertRaises(AssertionError):
            cover({(0, 0), (1, 0)}, {0: 0, 1: 0})
        with self.assertRaises(AssertionError):
            solve({(0, 0): 1.01}, [0], [0])
        with self.assertRaises(AssertionError):
            solve({}, [0, 0], [0])
        self.assertEqual(solve({}, [], []), {})

    def test_collisions(self):
        self.assertEqual(greedy([[0, 1], [0]]), {0: 0})
        result = align(["one", "two"], ["a", "b"], "1110", [])
        self.assertEqual(result["greedy"], {0: 0})
        self.assertEqual(result["joint"], {0: 1, 1: 0})
        self.assertEqual(result["necessary"], result["joint"])
        self.assertEqual(align(["one", "two"], ["a", "b"], "1111", [])["necessary"], {})
        self.assertEqual(
            align(["repair bike", "mow lawn"], ["mow lawn", "repair bike"], "1111", [])[
                "joint"
            ],
            {0: 1, 1: 0},
        )
        with self.assertRaises(AssertionError):
            align(["a"], ["b"], "11", [])

    def test_assertion_not_turn(self):
        a, b, c = [1, 0, 1], [1, 1, 1], [2, 0, 0.3]
        answer = choices([[a, c], [b], []], [a, None, None], [])
        self.assertEqual(answer["joint_span"], [a, b, None])
        self.assertEqual(answer["first_turn"], [a, None, None])
        self.assertEqual(answer["joint_turn"], [c, b, None])
        self.assertEqual(answer["qwen"], [a, None, None])
        self.assertFalse(unique_minute({1: ("car", 8, 0), 2: ("car", 8, 0)}))
        self.assertTrue(unique_minute({1: ("car", 8, 0), 2: ("van", 8, 0)}))

    def test_preserve_reports(self):
        bank = {
            "u1": [(0, 6, "a bike"), (7, 24, "repair chain soon")],
            "u2": [(0, 15, "one two foo bar")],
        }
        ptr = {"u1": [[0, 0, 6]], "u2": [[0, 0, 15]]}
        claim = {"u1": (1, "repair")}
        after, fallback = allocate(bank, ptr, claim, {"foo"}, limit=34)
        self.assertFalse(fallback)
        size, rows = restore_compact(bank, after)
        self.assertLessEqual(size, 34)
        self.assertEqual(rows["u1"][0][2], "repair chain soon")
        self.assertIn("foo", rows["u2"][0][2])
        self.assertEqual(allocate(bank, ptr, claim, set(), limit=27), (ptr, 1))
        self.assertEqual(ptr["u1"][0], [0, 0, 6])

    def test_visible(self):
        bank = {"u1": [(0, 8, "web page"), (9, 26, "tall red bus here")]}
        ptr = [[0, 0, 8]]
        weights = {w: 400 for w in ("red", "bus")}
        changed = optimize("u1", bank["u1"], ptr, weights)
        before, _ = restore_compact(bank, {"u1": ptr})
        after, sources = restore_compact(bank, {"u1": changed})
        self.assertLessEqual(after, before)
        self.assertEqual(sources["u1"][0][2], "red bus")
        self.assertEqual(optimize("u1", bank["u1"], ptr, {}), ptr)

    def test_ambiguous(self):
        groups = [[["u1", "u2"]], [["u3"]]]
        lookup = {"u1": [{"bike", "repair"}], "u3": [{"shop", "visit"}]}
        labels = ["shop visit", "bike repair"]
        self.assertEqual(measure(groups, labels, lookup, False), (0, 1))
        lookup["u2"] = lookup["u1"]
        self.assertEqual(measure(groups, labels, lookup, False), (0, 2))

    def test_context_limit(self):
        case = {"lines": ["one"], "order": [0], "q": "when", "options": [[]]}
        cap, size = clip(case, {}, 0)
        self.assertEqual(cap, 200)
        with self.assertRaises(AssertionError):
            clip(case, {}, size + 1)
        case["q"] = "a" * 16000
        with self.assertRaises(AssertionError):
            clip(case, {}, 0)
