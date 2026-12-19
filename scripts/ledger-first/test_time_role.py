"""Semantic boundaries, not assertions of real-world truth."""

import unittest
from itertools import product

from neighbor_trial import proof
from role_clauses import recover
from role_extract import task
from role_panel import target_index
from role_rules import decision, decode, facts


class TimeRoleTests(unittest.TestCase):
    def test_logic(self):
        rows = [
            {"kind": k, "anchored": a, "localAction": b, "support": c, "veto": d}
            for k in range(9)
            for a, b, c, d in product((False, True), repeat=4)
        ]
        expected = proof("TimeRole", rows)
        self.assertEqual([decision(r) for r in rows], expected)
        for r, x in zip(rows, expected, strict=True):
            self.assertIn(x, (0, r["kind"]))
            if 1 <= x <= 3:
                self.assertTrue(r["localAction"] and not r["veto"])

    def test_support(self):
        def check(text, slot, kind=2):
            words = text.split()
            obj = {
                "status": kind,
                "cue": words.index("finished") + 1,
                "action": words.index("finished") + 1,
                "event": words.index("task") + 1,
                "link": slot,
            }
            return decision(facts(words, obj))

        self.assertEqual(check("I finished task on TARGET", 4), 2)
        self.assertEqual(
            check("I finished task on OTHER before the TARGET deadline", 4), 0
        )
        self.assertEqual(check("I finished task by TARGET", 4), 0)
        self.assertEqual(check("I finished task by TARGET", 4, 7), 7)
        self.assertEqual(check("I might have finished task on TARGET", 6), 0)
        self.assertEqual(check("She finished task on TARGET ?", 4), 0)

    def test_bounds(self):
        words = ["I", "paid", "on", "TARGET"]
        req = task(words)
        self.assertEqual(decode(req, ""), {})
        with self.assertRaises(ValueError):
            decode(req, "1|4|2|2|3|0|0|0|0|0")
        with self.assertRaises(ValueError):
            decode(req, "1|2")
        self.assertEqual(target_index("On May 1 and May 3", 13), 4)

    def test_repair(self):
        def check(join, role=2, label="deadline", anchors=("x",)):
            first = {"text": join, "end": 0, "verified": [{"event": "x", "role": role}]}
            second = {
                "start": len(join),
                "label": label,
                "verified": [],
                "anchors": anchors,
                "target": 9,
                "day": "--04-12",
                "origin": 6,
                "since": 10,
            }
            return recover([first, second])

        self.assertEqual([r["role"] for r in check(" ahead of the ")], [5])
        self.assertEqual(check(" before the ", role=4), [])
        self.assertEqual(check(" before the ", label="meeting"), [])
        self.assertEqual(check(" before the ", anchors=["other"]), [])
        for join in (
            " before a different project's ",
            " instead of ",
            ". Before the ",
            " ignoring the ",
            " after missing the ",
        ):
            self.assertEqual(check(join), [])


if __name__ == "__main__":
    unittest.main()
