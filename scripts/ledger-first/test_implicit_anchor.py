"""Untrained, deliberately conflicting topic and time cues. No benchmark input."""

import unittest

import numpy as np
from implicit_anchor import boost, describe, event_hint, lexical_day, ranked, topic_hint


class ImplicitTimeTest(unittest.TestCase):
    def setUp(self):
        # The after report comes first in the conversation.
        self.records = list(
            map(
                describe,
                [
                    "On 2026-03-15 I got my red bike back.",
                    "I bought a red bike on 2024-12-10.",
                    "The blue bike had a flat tire on 2026-03-13.",
                    "We moved on March 14, 2026.",
                    "On March 13, 2026 the chain broke on my red bike.",
                    "I planned the move for March 21, 2026.",
                    "The bike is in the shed.",
                ],
            )
        )
        self.scores = np.array([0.72, 0.83, 0.62, 0.21, 0.74, 0.12, 0.57])

    def test_direction(self):
        for cue, side, want in [
            ("just before", -1, 4),
            ("after", 1, 0),
            ("around the time of", 0, 4),
        ]:
            question = f"What happened to my red bike {cue} the move?"
            self.assertEqual(event_hint(question, self.records), ("resolved", 3, side))
            orders, trace = ranked(question, self.records, self.scores)
            self.assertEqual(orders["dense"][0], 1)
            self.assertEqual(orders["event"][0], want)
            self.assertEqual(trace["side"], side)
            self.assertEqual(boost(self.records, 3, side)[3], 0)
            self.assertEqual(boost(self.records, 3, side)[6], 0)

    def test_ambiguity_and_copies(self):
        q = "What happened to the bike around the move?"
        duplicate = self.records + [self.records[3]]
        self.assertEqual(event_hint(q, duplicate), ("resolved", 3, 0))
        other = self.records + [describe("We moved on 2026-08-10.")]
        self.assertEqual(event_hint(q, other), ("ambiguous", None, 0))
        orders, _ = ranked(q, other, np.append(self.scores, 0.1))
        np.testing.assert_array_equal(orders["dense"], orders["event"])

    def test_abstain(self):
        for question, reason in [
            ("When did I move?", "no_cue"),
            ("Which bike did I mention during our chats?", "generic"),
            ("What happened before the picnic?", "unsupported"),
            ("Which bike after the move and before the wedding?", "complex"),
        ]:
            self.assertEqual(event_hint(question, self.records), (reason, None, 0))
        for text in [
            "I planned the move for March 20, 2026.",
            "If I moved on March 20, 2026.",
            "I never moved on March 20, 2026.",
            "We moved on March 20, 2026 or March 21, 2026.",
            "We moved on 2026-02-30.",
            "We moved last week.",
        ]:
            self.assertEqual(
                event_hint("What broke after we moved?", [describe(text)])[0],
                "unsupported",
            )

    def test_counterexamples(self):
        q = "What happened to my red bike just before the move?"
        # Plausible but wrong identity can still outrank the correct bike.
        scores = self.scores.copy()
        scores[2] = 0.81
        orders, _ = ranked(q, self.records, scores)
        self.assertEqual(orders["event"][0], 2)
        # A figurative use matches the literal event. Never assert this as fact.
        figurative = describe("I was moved by the music on 2026-06-04.")
        self.assertEqual(event_hint(q, [figurative])[0], "resolved")

    def test_topic_and_locality(self):
        empty = [describe("No date.")] * 24
        reports = empty + [self.records[0]]
        self.assertIsNone(topic_hint("bike", reports, list(range(25))))
        self.assertEqual(topic_hint("bike", reports, [24]), 24)
        self.assertEqual(boost(reports, 24)[23], 0)
        self.assertGreater(boost(reports, 24, positions=True)[23], 0.99)
        self.assertIsNone(lexical_day("a tree", self.records))
        self.assertEqual(lexical_day("chain broke", self.records), self.records[4].day)


if __name__ == "__main__":
    unittest.main()
