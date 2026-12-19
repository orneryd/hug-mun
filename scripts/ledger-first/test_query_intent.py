"""Synthetic minimal pairs. All actors and events are fictional."""

import unittest

from query_intent import Ask, classify, compile_roles, label


class QueryTest(unittest.TestCase):
    def test_request(self):
        for ask, fragments in [
            (
                Ask.UNKNOWN,
                [
                    "",
                    "if I attended",
                    "when I might finish",
                    "when I attended the scheduled visit",
                    "when I did not finish",
                    "when I completed the planned ride",
                ],
            ),
            (Ask.NOMINAL, ["my appointment", "the gala", "her interview"]),
            (
                Ask.ACTUAL,
                [
                    "when I attended the gala",
                    "when did I attend my appointment?",
                    "the visit took place",
                    "my actual attendance",
                ],
            ),
            (
                Ask.COMPLETE,
                [
                    "when I finished testing",
                    "completion of the ride",
                    "when did I complete it",
                ],
            ),
            (
                Ask.DECISION,
                [
                    "when I decided to go",
                    "when did I book the visit",
                    "when I scheduled my appointment",
                    "when I rescheduled the ride",
                ],
            ),
            (
                Ask.SCHEDULE,
                [
                    "the visit was scheduled for",
                    "my planned visit",
                    "when will testing be completed",
                    "what date did I book the ride for",
                    "when is the appointment scheduled for",
                ],
            ),
            (Ask.DEADLINE, ["my completion deadline", "when is the report due"]),
        ]:
            for ref in fragments:
                with self.subTest(ref=ref):
                    self.assertEqual(classify(ref), ask)

    def test_gate(self):
        for qualified in (True, False):
            for ask in Ask:
                kinds = compile_roles(ask, qualified)
                self.assertEqual(label(ask, qualified), next(iter(kinds), 0))
                if ask in (Ask.ACTUAL, Ask.COMPLETE):
                    self.assertTrue(set(kinds) <= {1, 2})
                    self.assertIn(2, kinds)
                if 4 in kinds:
                    self.assertTrue(
                        ask == Ask.SCHEDULE or (ask == Ask.NOMINAL and qualified)
                    )
                    self.assertEqual(kinds, (4,))
                if ask == Ask.UNKNOWN:
                    self.assertFalse(kinds)

    def test_planning(self):
        from query_planning import planning

        for text, want in [
            ("when I’m planning to visit", Ask.SCHEDULE),
            ("we plan to attend the workshop", Ask.SCHEDULE),
            ("the workshop I booked", Ask.NOMINAL),
            ("when I booked the workshop", Ask.DECISION),
            ("when I planned to finish the book", Ask.NOMINAL),
            ("when did I plan to attend", Ask.NOMINAL),
            ("when I attended the workshop", Ask.ACTUAL),
            ("if I plan to attend", Ask.UNKNOWN),
            ("I am not planning to leave", Ask.UNKNOWN),
            ("when I completed the project", Ask.COMPLETE),
        ]:
            with self.subTest(text=text):
                self.assertEqual(planning(text), want)
