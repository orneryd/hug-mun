"""Synthetic checks of the parser, comparable fields and joint policy."""

import unittest

from contradiction import (
    aliases,
    candidate,
    canon,
    compare,
    endpoint,
    field,
    inspect,
    joint,
    verify,
)
from contradiction_trial import STRICT
from fact_times import OCCURRED, SCHEDULED
from qualified_rules import parse
from reconsider import describe
from requery import index


class TestContradiction(unittest.TestCase):
    def read(self, request, source, kind=OCCURRED):
        ws = request.split()
        pointer = {
            "lo": 1,
            "hi": len(ws),
            "actor": 1,
            "action": 2,
            "ordinal": 0,
            "role": "completion",
        }
        q = endpoint(
            ws, canon(ws[1]), kind, describe(ws, pointer), parse(request, True)
        )
        bank, _ = index("S", {1: source}, {})
        (w,) = bank.values()
        return inspect(w, "S", q)

    def test_people(self):
        q = "Mara met Sasha at home"
        signals, _ = self.read(
            q, "Mara met Alexander aka Sasha at the bookstore on May 1, 2024."
        )
        self.assertEqual([signals[k] for k in ("actor", "person", "place")], [1, 1, -1])
        signals, _ = self.read(q, "She met her at home on May 1.")
        self.assertEqual([signals[k] for k in ("actor", "person", "place")], [0, 0, 1])
        signals, _ = self.read(q, "Sasha met Mara at home on May 1.")
        self.assertEqual(
            [signals[k] for k in ("actor", "person", "place")], [-1, -1, 1]
        )
        self.assertFalse(aliases(["She", "aka", "Mara"]))

    def test_time(self):
        q = "I repaired my bike on June 3 2024"
        for year, expected in [("", 0), (", 2024", 1), (", 2023", -1)]:
            s, _ = self.read(q, "I fixed my bicycle on June 3" + year + ".")
            self.assertEqual((s["year"], s["day"], s["object"]), (expected, 1, 1))
        s, _ = self.read(q, "Mara repaired the laptop on July 7, 2023.", SCHEDULED)
        self.assertEqual(
            [s[k] for k in ("object", "day", "year", "role")], [-1, 0, 0, 0]
        )
        s, _ = self.read(q, "I repaired my laptop on July 7, 2023.", SCHEDULED)
        self.assertEqual(
            [s[k] for k in ("object", "day", "year", "role")], [-1, 0, 0, -1]
        )
        s, yes = self.read(q, "Mara never repaired the laptop on July 7, 2023.")
        self.assertFalse(any(s.values()) or yes)

    def test_identifiers(self):
        for key, value in [
            ("case 44", -1),
            ("room 33", 0),
            ("case 33", 1),
            ("case", 0),
        ]:
            s, _ = self.read(
                "Mara closed case 33", "Mara closed " + key + " on May 2, 2024."
            )
            self.assertEqual(s["serial"], value)
        self.assertEqual(compare("order", 1, 2, set()), -1)
        self.assertEqual(field(None, "B"), {"left": 0, "right": 1})

    def test_repair_at_home(self):
        q = "I repaired my bike at home"

        def choice(uid, place, day):
            signal, yes = self.read(
                q, f"I repaired my bike at {place} on June {day}, 2024."
            )
            self.assertTrue(yes)
            return candidate(uid, signal, yes, STRICT)

        a = {
            "old": choice(2, "the garage", 2),
            "other": 0,
            "locked": False,
            "candidates": [choice(4, "home", 3), choice(6, "the office", 4)],
        }
        b = {
            "old": candidate(0, {}, False, ()),
            "other": 2,
            "locked": False,
            "candidates": [],
        }
        ambiguous = a | {"candidates": [*a["candidates"], choice(8, "home", 5)]}
        self.assertEqual(joint(a, b), [4, 0])
        self.assertEqual(joint(ambiguous, b), [0, 0])
        verify([[a, b], [ambiguous, b]], [])

    def test_joint(self):
        def row(uid, s=-1, yes=True):
            return candidate(uid, {"serial": s}, yes, ["serial"])

        a = {
            "old": row(1),
            "other": 2,
            "locked": False,
            "candidates": [row(3, 1), row(4), row(5, 1, False), row(2, 1)],
        }
        b = {"old": row(2, 0), "other": 1, "locked": False, "candidates": []}
        cases = [
            (a, b, [3, 2]),
            (a | {"locked": True}, b, [1, 2]),
            (a | {"old": row(0)}, b, [0, 2]),
            (a | {"old": row(1, 0)}, b, [1, 2]),
            (a | {"candidates": []}, b, [0, 2]),
            (a | {"candidates": [row(3, 1), row(6, 1)]}, b, [0, 2]),
            (a, b | {"old": row(2), "candidates": [row(3, 1)]}, [0, 0]),
        ]
        for x, y, expected in cases:
            self.assertEqual(joint(x, y), expected)
        verify([[x, y] for x, y, _ in cases], [[row(1), row(2, 0), row(3, 1)]])


if __name__ == "__main__":
    unittest.main()
