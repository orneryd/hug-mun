import unittest
from itertools import product

from packing import Offer, Pages, partition, protections


class Joint(unittest.TestCase):
    def test_subset_oracle(self):
        left, right = set("ab"), set("cd")
        sets = [
            {k for k, bit in zip("abcd", bits) if bit}
            for bits in product((0, 1), repeat=4)
        ]
        for costs in product(range(1, 5), repeat=4):
            fees = dict(zip("abcd", costs))

            def cost(s, fees=fees):
                return sum(fees[k] for k in s)

            for locks in sets:
                cap = max(5, cost(left))
                got = partition(left, right, fees, locks, cap)
                self.assertEqual(got & locks, left & locks)
                self.assertEqual(
                    cost(got),
                    max(
                        cost(u)
                        for u in sets
                        if (u ^ left).isdisjoint(locks) and cost(u) <= cap
                    ),
                )

    def test_no_split(self):
        p = Pages(
            {"a"},
            {"b"},
            {"a": 6, "b": 6, "c": 6},
            (0, 0),
            10,
            set(),
            set(),
            protections(set(), set(), {}),
        )
        self.assertEqual(
            p.pack([Offer("c", frozenset("c"), frozenset(), 0)], {}, "joint_keep"),
            (None, {"a"}, {"b"}, (6, 6)),
        )

    def test_move_and_anchor(self):
        p = Pages(
            {"a"},
            set("bd"),
            {"a": 5, "b": 4, "d": 5, "c": 4},
            (1, 1),
            10,
            set(),
            set(),
            protections(set(), set(), {}),
        )
        offer = Offer("c", frozenset("c"), frozenset(), 1)
        self.assertIsNone(p.pack([offer], {}, "last_keep")[0])
        self.assertEqual(
            p.pack([offer], {}, "joint_keep"), ("c", set("ab"), set("dc"), (10, 10))
        )
        self.assertIsNone(
            p.pack([Offer("c", frozenset("c"), frozenset("b"), 1)], {}, "joint_keep")[0]
        )

    def test_endpoint(self):
        links = protections(
            set("abx"), set("ab"), {"a": [("pair", "x")], "b": [("timeline", "x")]}
        )
        p = Pages(
            {"a"},
            {"b"},
            {"a": 9, "b": 9, "c": 7, "d": 2},
            (1, 1),
            10,
            set(),
            {"a"},
            links,
        )
        queue = [Offer("c", frozenset("cd"), frozenset(), 1)]
        ranks = {"a": 0, "b": 1, "c": 2}
        self.assertIsNone(p.pack(queue, ranks, "joint")[0])
        self.assertEqual(
            p.pack(queue, ranks, "pair_keep"), ("c", {"a"}, set("cd"), (10, 10))
        )
        self.assertIsNone(p.pack(queue, dict(ranks, b=2), "pair_keep")[0])
        self.assertIsNone(
            p.pack([Offer("c", frozenset("cd"), frozenset(), 2)], ranks, "pair_keep")[0]
        )

    def test_insertion_before_swap(self):
        p = Pages(
            {"a"},
            {"b"},
            {"a": 9, "b": 8, "c": 9, "d": 1},
            (1, 1),
            10,
            set(),
            {"a"},
            protections(set(), set(), {}),
        )
        q = [Offer(k, frozenset(k), frozenset(), 1) for k in "cd"]
        self.assertEqual(p.pack(q, {"a": 0, "b": 1, "c": 2, "d": 1}, "joint")[0], "d")
