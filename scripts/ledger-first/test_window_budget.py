import itertools
import unittest

from window_joint import assign, choose
from window_pack import extend
from window_select import diversify, score, strength


class TestWindow(unittest.TestCase):
    def test_protected_prefix_and_caps(self):
        before = [4, 1]
        ranked = [1, 3, 2, 4, 5]
        sizes = {1: 5000, 2: 750, 3: 8000, 4: 10000, 5: 200}
        self.assertEqual(extend(before, ranked, sizes, 16000, 48), [4, 1, 2, 5])
        self.assertEqual(extend(before, ranked, sizes, 32000, 3), [4, 1, 3])
        self.assertEqual(before, [4, 1])
        with self.assertRaises(AssertionError):
            extend(before, ranked, sizes, 14999, 24)
        with self.assertRaises(AssertionError):
            extend([4, 4], ranked, sizes, 32000, 24)

    def test_discount_competing_date(self):
        nearby = strength(["bicycle", "TARGET", "then", "shop", "OTHER"])
        opposite = strength(["bicycle", "OTHER", "then", "shop", "TARGET"])
        for q in [set(nearby), set(opposite)]:
            self.assertFalse({"other", "target"} & q)
        a = set(strength(["bicycle", "TARGET"]))
        self.assertTrue(a)
        self.assertEqual(
            score(a, set(), nearby, {}, False), score(a, set(), opposite, {}, False)
        )
        self.assertGreater(
            score(a, set(), nearby, {}, True), score(a, set(), opposite, {}, True)
        )
        self.assertEqual(
            score(a, a, nearby, {}, True), 0.25 * score(a, set(), nearby, {}, True)
        )

    def test_reserve_requires_a_common_event_key(self):
        ids = [4, 1, 2]
        roles = {4: 1, 1: 0, 2: 0, 3: -1}
        events = {4: "one", 1: "", 2: "", 3: "two"}
        self.assertEqual(diversify(ids, [3], roles, events), ids)
        self.assertEqual(diversify(ids, [3], roles, events | {3: "one"}), [4, 1, 3])
        self.assertEqual(diversify([4], [3], roles, events), [4])

    def test_optimum(self):
        triples = list(itertools.product(range(3), repeat=3))
        for x, y in itertools.product(triples, repeat=2):
            a, b = ({j: v for j, v in enumerate(t, 1)} for t in (x, y))
            l, r = assign(a, b, True)
            self.assertFalse(l and l == r)
            self.assertTrue((not l or a[l]) and (not r or b[r]))
            best = max(
                a.get(i, 0) + b.get(j, 0)
                for i in range(4)
                for j in range(4)
                if i != j or i == 0
            )
            self.assertEqual(a.get(l, 0) + b.get(r, 0), best)

    def test_distinct_keeps_weak_side_empty(self):
        self.assertEqual(assign({2: 1}, {2: 2}, True), (0, 2))
        self.assertEqual(assign({2: 1}, {2: 2}, False), (2, 2))
        self.assertEqual(assign({1: 0}, {}, True), (0, 0))

    def test_original_terms_fill_a_missing_side(self):
        args = (
            [{"repair"}, set()],
            [{"repair"}, {"return"}],
            {1: {"repair": 1}, 2: {"return": 1}},
            {},
        )
        self.assertEqual(choose(*args, False, True), (1, 0))
        self.assertEqual(choose(*args, True, True), (1, 2))
