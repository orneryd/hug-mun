"""Local interval boundary, parser and context controls."""

import unittest
from datetime import date

from epoch_bridge import CASES, pair, scheduled
from epoch_ingest import FIXTURES, extract
from epoch_trial import INTRO, LIMIT, endpoint, fit, split


class EpochTest(unittest.TestCase):
    def test_normalization(self):
        rows = [extract("c", i, t) for i, t in enumerate(FIXTURES, 1)]
        self.assertTrue(
            all(
                r["amount"] == 2
                and r["factor"] == 7
                and r["day"] == date(2024, 2, 23).toordinal()
                for r in rows
            )
        )
        self.assertTrue(rows[0]["direct"] and rows[0]["same"])
        self.assertTrue(rows[1]["ended"] and rows[1]["immediate"] and rows[1]["same"])
        self.assertFalse(any(r["same"] for r in rows[2:6]))
        self.assertFalse(rows[-1]["clean"])
        for text in [
            "Testing lasted two weeks.",
            "Testing started on 2025-02-29 for two days.",
            "Testing started on 2024-03-01 for a month.",
        ]:
            self.assertIsNone(extract("c", 1, text))

    def test_cross_turn(self):
        rows = [pair("demo", (1, x), 2, y) for x, y in CASES]
        self.assertEqual(
            [r["span"]["same"] for r in rows], [True, False, False, False, False, False]
        )
        self.assertEqual(rows[0]["priorEnd"], date(2024, 3, 1).toordinal())
        self.assertNotEqual(rows[1]["priorSubject"], rows[1]["subject"])

    def test_schedule(self):
        text = "A seminar starting May 16, 2024, lasting 3 weeks."
        r = extract("c", 1, text)
        r["role"] = "S"
        self.assertTrue(scheduled(r, text))
        self.assertFalse(scheduled(r, "I finished on May 16, 2024, after 3 weeks."))
        self.assertFalse(
            scheduled(r, "A seminar starting May 16, 2024, lasting about 3 weeks.")
        )

    def test_routes(self):
        self.assertEqual(
            split("How many days between departure and arrival?"),
            ("departure ", "arrival"),
        )
        self.assertEqual(
            split("How many days after the opening did we leave?"),
            ("the opening ", "we leave"),
        )
        self.assertIsNone(split("How many files between imports and exports?"))
        x = {
            "link": {
                "label": "shipping deadline",
                "mode": "by",
                "turn": 1,
                "literal": 25,
            }
        }
        self.assertFalse(endpoint("d", "start of shipping", [x])["eligible"])
        self.assertTrue(endpoint("d", "shipping deadline", [x])["eligible"])
        y = endpoint("d", "shipping deadline", [x, x])
        self.assertEqual(y["score"], y["runner"])

    def test_budget(self):
        tail = "[Turn 2] " + "z" * 400
        text = INTRO + "[Turn 1] "
        text = text + "a" * (LIMIT - len(text) - len(tail) - 1) + "\n" + tail
        out = fit(text, "derived days\n", {2})
        self.assertEqual(len(out), LIMIT)
        self.assertIn("derived days", out)
        self.assertTrue(out.endswith(tail))
        self.assertEqual(fit(text, "derived days\n", {1, 2}), text)
