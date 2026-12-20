"""Local guard and retrieval checks, independent of the sealed evidence."""

import unittest
from itertools import product

from actor_context import choose, transfer


def frame(actor="", action="collect"):
    return [actor, action, "bicycle", [], [], False, False]


class Guard(unittest.TestCase):
    def test_policy(self):
        for known, same, earlier, clean, n in product(
            [False, True], [False, True], [False, True], [False, True], range(3)
        ):
            raw = "Collected bicycle." if clean else "She collected bicycle."
            history = [("Visited shop.", [frame(x)]) for x in ["alice", "bea"][:n]]
            checks = []
            got = transfer(
                (raw, [frame("sam" if known else "")]), history, same, earlier, checks
            )
            self.assertEqual(
                got,
                "alice" if not known and same and earlier and clean and n == 1 else "",
            )
            self.assertEqual(
                checks[0], list(map(int, (known, same, earlier, clean, n, bool(got))))
            )

    def test_singleton_distinct(self):
        entry = ("Alice visited.", [frame("alice")])
        self.assertEqual(
            transfer(("Collected bicycle.", [frame()]), [entry, entry], True, True, []),
            "alice",
        )

    def test_both_required(self):
        q, d, a = "When did Alice visit?", "Collected bicycle.", "Alice visited."
        before = "Bob collected bicycle."
        parsed = {
            q: ([], [frame("alice", "visit")]),
            d: ([], [frame()]),
            a: ([], [frame("alice", "visit")]),
            before: ([], [frame("bob")]),
        }
        mat = {
            "u1": [(0, len(before), before)],
            "u2": [(0, len(a), a), (20, 20 + len(d), d)],
        }
        frames = {(1, 0): parsed[before][1], (2, 0): [], (2, 1): parsed[d][1]}
        picks, _ = choose(mat, [q, d], parsed, frames, {1: 8}, True, [])
        for name in ("prior", "source", "explicit", "question"):
            self.assertEqual(picks[name][1][0], [1, 0])
        self.assertEqual(picks["both"][1][0], [2, 1])
        self.assertEqual(parsed[d][1], [frame()])
        mat["u2"][0] = (100, 100 + len(a), a)
        picks, _ = choose(mat, [q, d], parsed, frames, {1: 8}, True, [])
        self.assertEqual(picks["both"][1][0], [1, 0])

    def test_protection(self):
        from actor_context_extra import protect

        items = [[2, 1], [4, 1], [6, 0]]
        for options in ([], [[4, 0]], [[8, 0]]):
            self.assertEqual(protect(items, options), items)
        self.assertEqual(protect(items, [[4, 1]]), [[4, 1], [2, 1], [6, 0]])
        self.assertEqual(protect([], items), [])
