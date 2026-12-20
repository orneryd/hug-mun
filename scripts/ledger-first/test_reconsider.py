"""Constructed counterexamples for reopening and retaining endpoint choices."""

import unittest

from qualified_rules import parse
from reconsider import (
    bid,
    choose,
    describe,
    outcome,
    retain,
    strength,
    verify,
    verify_retention,
)
from reconsider_trial import candidates
from requery import index


class TestReconsider(unittest.TestCase):
    def test_decisions(self):
        a = bid("S", 1, False, 2, [(4, 3, 2), (3, 4, 1)])
        b = bid("S", 2, False)

        def case(x, y=b, checked=3, verified=True):
            return {"a": x, "b": y, "checked": checked, "verified": verified}

        rows = [
            case(a),
            case(a, checked=1),
            case(a, verified=False),
            case(a, b | {"old": 3}),
            case(a, a | {"old": 2}),
            case(a | {"old": 0}),
        ]
        expected = [[3, 3], [3, 0], [3, 0], [1, 0], [1, 0], [3, 3]]
        for change in [
            {"source": "T"},
            {"visible": False},
            {"compatible": False},
            {"support": 0},
            {"protectedChoice": True},
            {"runner": 4},
            {"runner": 5},
            {"previous": 3},
            {"challenger": 0},
        ]:
            rows.append(case(a | change))
            expected.append([1, 0])
        self.assertEqual([outcome(r) for r in rows], expected)
        self.assertEqual(choose(a | {"old": 2}, a), 2)
        verify(rows)
        checks = []
        self.assertEqual(
            [
                retain(*r, checks)
                for r in [(0, 2, 0), (1, 2, 0), (1, 2, 1), (1, 2, 2), (1, 0, 0)]
            ],
            [2, 1, 1, 2, 1],
        )
        verify_retention(checks)

    def test_competing_dates(self):
        docs = {
            1: "I completed my first Atlas review on April 2, 2024.",
            2: "I completed my first Atlas review on May 4, 2024.",
        }
        bank, _ = index("S", docs, {})
        words = ["I", "completed", "my", "first", "Atlas", "review"]
        request = describe(
            words,
            {
                "lo": 1,
                "hi": 6,
                "actor": 1,
                "action": 2,
                "ordinal": 4,
                "role": "completion",
            },
        )
        ask = parse(" ".join(words), True)
        results = [strength(w, "S", request, ask) for w in bank.values()]
        self.assertEqual(results[0], results[1])
        self.assertGreaterEqual(results[0][0], 3)
        tied = bid(
            "S",
            0,
            False,
            0,
            [(v[0], u, v[1]) for u, v in zip(bank, results, strict=True)],
        )
        self.assertEqual(choose(tied, bid("S", 0, False)), 0)
        for text in [
            "I never completed my first Atlas review",
            "I completed my second Atlas review",
            "We completed my first Atlas review",
            "Mara completed my first Atlas review",
            "I planned to complete my first Atlas review",
            "I might complete my first Atlas review",
        ]:
            with self.subTest(text=text):
                ws, _ = index("S", {1: text + " on April 2, 2024."}, {})
                self.assertEqual(
                    strength(next(iter(ws.values())), "S", request, ask), (0, 0)
                )

    def test_two_actions_one_window(self):
        # Distinct assertion IDs from a common date survive the locked control.
        bank, _ = index(
            "S",
            {
                1: "We arrived and checked in on April 3, 2024.",
                2: "I left on April 4, 2024.",
            },
            {},
        )
        u, v = bank
        old = {"a": 2 * u + 1, "b": 2 * u}
        table = {"a": {u: (1, 1), v: (6, 1)}, "b": {u: (4, 2), v: (1, 1)}}
        for arm, expected in [
            ("locked", 2 * u + 1),
            ("added", 2 * u + 1),
            ("open", 2 * v),
        ]:
            x = candidates(
                "S", arm, old, dict.fromkeys("ab", False), table, bank, set()
            )
            self.assertEqual(choose(x["a"], x["b"]), expected)
            self.assertEqual(choose(x["b"], x["a"]), 2 * u)
