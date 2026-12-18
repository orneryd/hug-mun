"""Offline tests of transcript-only inputs, promotion traces and context ceilings."""

import tempfile
import unittest
from pathlib import Path

from reader import load
from temporal_classify import ROLES, dated, infer, local
from temporal_packets import check, pack


class TestTemporalTrial(unittest.TestCase):
    def test_source_and_clock(self):
        observations = list(
            dated(
                [
                    [1, "Worked on 2024-02-30."],
                    [2, "No date."],
                    [3, "Started 2024-02-29. Deadline 2024-06-01."],
                ]
            )
        )
        self.assertEqual(len(observations), 1)
        self.assertEqual(observations[0][:2], (3, "2024-02-29"))
        for text, role in [
            ("Today is April 5, 2024.", "C"),
            ("Scheduled for 2024-02-01.", "B"),
            ("I completed my trip on 2024-02-01.", "A"),
            ("April 5, 2024", "D"),
        ]:
            self.assertEqual(local(text), role)

    def test_untrusted_proposal(self):
        class Fake:
            count = 0

            def complete(self, identity, body):
                self.count += 1
                self.payload = body
                return "A, plus invented 2024-10-12"

        fake = Fake()
        with tempfile.TemporaryDirectory() as folder:
            for _ in range(2):
                self.assertEqual(
                    infer(fake, "luna", {"date": "2024-09-01"}, Path(folder)), "D"
                )
            self.assertEqual(fake.count, 1)
            self.assertFalse(fake.payload["store"])
            cached = load(next(Path(folder).glob("*.json")))
            self.assertFalse(cached["valid"])
            self.assertIn(cached["role"], ROLES)

    def test_independent_traces(self):
        panel = {
            "Nodes": [
                {
                    "source": str(i),
                    "metric": "date/planned",
                    "report": turn,
                    "unit": "day",
                }
                for i, turn in enumerate((1, 5))
            ],
            "Questions": [["0"]] * 3,
        }
        results = [
            [{"Source": "1", "Reads": n, "Promoted": n == 3}] for n in range(1, 4)
        ]
        self.assertEqual(check(panel, results), 1)
        results[1][0]["Promoted"] = True
        with self.assertRaises(AssertionError):
            check(panel, results)

    def test_budget_and_provenance(self):
        messages = {k: "x" * 1700 for k in range(1, 36)}
        messages[35] = "I scheduled the trip for March 1, 2024."
        nodes = [
            {"report": 35, "metric": "date/planned", "value": "March 1, 2024"},
            {"report": 1, "metric": "count/tools", "value": "15", "unit": "count"},
        ]
        hits = [{"Source": "0", "Promoted": True}]
        args = (
            "When was the trip scheduled?",
            list(range(1, 25)),
            nodes,
            hits,
            messages,
        )
        text, ids = pack(*args)
        self.assertLessEqual(len(text), 16000)
        self.assertEqual(ids, sorted(set(ids)))
        self.assertIn(35, ids)
        self.assertIn("planned? March 1, 2024", text)
        self.assertNotIn("count/tools", text)
        self.assertNotIn(35, pack(*args, expand=False)[1])
