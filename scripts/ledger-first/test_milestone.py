"""Offline acceptance checks. Requires the checked Lean module on LEAN_PATH."""

import unittest
from datetime import date

from milestone import decide, hint, propose


def proposal(text):
    return propose("demo", 2, text)


class BindingTest(unittest.TestCase):
    def test_exact_days(self):
        cases = [
            (
                "Boxes arrived on 2024-02-28, 1 day later inspection began.",
                "2024-02-29",
            ),
            ("Today is 2024-01-01, yesterday we left.", "2023-12-31"),
            ("Today is 2024-12-31, tomorrow we leave.", "2025-01-01"),
            ("We launched on 2024-05-03, 2 weeks earlier we signed.", "2024-04-19"),
        ]
        items = [proposal(s) for s, _ in cases]
        results = decide([m["link"] for m in items])
        for item, (text, expected), result in zip(items, cases, results, strict=True):
            self.assertEqual(item["span"], text[item["start"] : item["end"]])
            self.assertEqual(result[0], date.fromisoformat(item["span"]).toordinal())
            self.assertEqual(result[1], date.fromisoformat(expected).toordinal())
            self.assertIn("inferred " + expected, hint(item, result))

    def test_deadline_and_purpose(self):
        items = [
            proposal(text)
            for text in [
                "Finish packing by 2024-03-31, to allow two weeks for shipping.",
                "Finish packing by 2024-03-31, 2 days later dispatch begins.",
                "We left on 2024-03-31, leaving a week for preparation.",
                "Review scheduled for 2024-03-31.",
            ]
        ]
        results = decide([i["link"] for i in items])
        self.assertEqual(results, [[date(2024, 3, 31).toordinal(), None]] * 4)
        self.assertEqual(items[0]["link"]["label"], "Finish packing")
        self.assertEqual(items[0]["link"]["target"], "shipping")
        self.assertIn("two weeks", hint(items[0], results[0]))
        self.assertIn("start unknown", hint(items[0], results[0]))
        self.assertNotIn("inferred", hint(items[1], results[1]))
        self.assertEqual(items[3]["link"]["mode"], "on")

    def test_unsupported_or_contested(self):
        for text in [
            "Since 2024-03-31",
            "Tomorrow afternoon",
            "Met on 2023-02-29",
            "We left before 2024-01-05",
            "We paid for 2024-01-05",
        ]:
            self.assertIsNone(proposal(text))
        items = [
            proposal(text)
            for text in [
                "We did not arrive on 2024-01-02.",
                "We arrived on 2024-01-02 or 2024-01-03.",
                "They cancelled the trip on 2024-01-02.",
            ]
        ]
        self.assertEqual(decide([x["link"] for x in items]), [[None, None]] * 3)

    def test_malformed_and_out_of_range(self):
        x = proposal("We left on 2024-04-01, 2 days later we returned.")["link"]
        for bad in decide(
            [
                dict(x, **patch)
                for patch in [
                    {"scope": ""},
                    {"turn": 0},
                    {"literal": 0},
                    {"mode": "unknown"},
                    {"label": ""},
                    {"literal": 3652060},
                    {"disputed": True},
                ]
            ]
        ):
            self.assertEqual(bad, [None, None])
        for stated, derived in decide(
            [
                dict(x, **patch)
                for patch in [
                    {"offset": -1000000},
                    {"literal": 3652059},
                    {"target": x["label"]},
                    {"relation": "purpose"},
                    {"relation": "duration"},
                    {"target": ""},
                ]
            ]
        ):
            self.assertTrue(stated)
            self.assertIsNone(derived)

    def test_report_locality(self):
        a = proposal("We left on 2024-01-01.")
        b = propose("another", 2, "Today is 2024-01-10, tomorrow the ship docks.")
        self.assertEqual(
            decide([a["link"], b["link"]]),
            [
                [date(2024, 1, 1).toordinal(), None],
                [date(2024, 1, 10).toordinal(), date(2024, 1, 11).toordinal()],
            ],
        )
