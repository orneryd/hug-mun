"""Counterexamples with deliberately bad proposals and known offsets."""

import unittest

from witness_gate import elapsed, movement, witness
from witness_reader import body, mark


def cite(
    text, code="O2/1", query="repaired", year=2024, month=2, day=1, turn=1, condition=""
):
    event = {
        "month": month,
        "day": day,
        "year": year,
        "condition": condition,
        "turn": turn,
    }
    return witness(event, {str(turn): text}, code, query)


class Verification(unittest.TestCase):
    def test_offsets(self):
        text = "I repaired it on February 1, 2024."
        display, words, dates = mark(text)
        self.assertIn("[D1:February 1, 2024]", display)
        self.assertEqual(text[slice(*words[1])], "repaired")
        self.assertEqual(text[slice(*dates[0][:2])], "February 1, 2024")
        self.assertEqual(cite(text).reason, "accept")
        self.assertEqual(cite(text, "O99/1").reason, "out_of_bounds")
        self.assertEqual(cite(text, "O2/2").reason, "out_of_bounds")
        self.assertEqual(cite(text, "O0/0").reason, "malformed")
        self.assertEqual(cite(text, "O1/1").reason, "word")
        self.assertEqual(cite(text, "U").reason, "abstained")
        self.assertEqual(cite(text, condition="if paid").reason, "qualified")

    def test_missing_year(self):
        self.assertIsNone(cite("I repaired it on February 1.", year=None).day)
        self.assertIsNone(cite("I repaired it on February 1. In 2024 I left.").day)
        self.assertIsNone(cite("I repaired it on February 1, 2023.").day)

    def test_wrong_action_date(self):
        self.assertEqual(
            cite("I repaired it. I sold it on February 1, 2024.").reason, "boundary"
        )
        self.assertEqual(
            cite("I repaired it and sold it on February 1, 2024.").reason, "boundary"
        )
        self.assertEqual(
            cite("I repaired it on February 1, 2024 and February 3, 2024.").reason,
            "competing_date",
        )
        self.assertEqual(
            cite("I repaired it on February 1, 2024.", "O2/1", "sold").reason, "word"
        )

    def test_time_roles(self):
        text = "The repair was due February 1, 2024."
        self.assertEqual(cite(text, "D2/1", "repair deadline").reason, "accept")
        self.assertEqual(cite(text, "O2/1", "repair").reason, "role")
        self.assertEqual(cite(text, "D2/1", "repair").reason, "role")
        self.assertEqual(
            cite(
                "The repair was scheduled for February 1, 2024.",
                "S2/1",
                "scheduled repair",
            ).reason,
            "accept",
        )
        self.assertEqual(
            cite("I never repaired it on February 1, 2024.", "O3/1").reason, "qualified"
        )
        self.assertEqual(cite("I repaired it on February 1, 2024?").reason, "qualified")
        self.assertEqual(
            cite("The repair was cancelled on February 1, 2024.").reason, "qualified"
        )

    def test_distinct_and_elapsed(self):
        a = cite("I repaired it on February 1, 2024.")
        b = cite("I sold it on March 1, 2024.", query="sold", month=3, turn=2)
        self.assertEqual(elapsed(a, b, True), "29")
        self.assertEqual(elapsed(b, a, True), "29")
        self.assertEqual(elapsed(a, a, True), "U")
        self.assertEqual(elapsed(a, a, False), "0")
        self.assertEqual(
            elapsed(a, cite("I repaired it on February 1, 2024.", turn=2), True), "0"
        )
        self.assertEqual(elapsed(a, cite("No date."), False), "U")

    def test_reports(self):
        self.assertEqual(movement("Car drifted.", "2"), (1, 1))
        self.assertEqual(movement("Car drifted.", "1"), (0, 0))
        self.assertEqual(movement("Car crossed the line.", "2"), (3, 3))
        self.assertEqual(movement("Car went over the line.", "2"), (3, 3))
        self.assertEqual(movement("I heard it drifted.", "4"), (1, 0))
        self.assertEqual(movement("It never drifted.", "3"), (1, 0))
        self.assertEqual(movement("It drifted and drifted.", "2"), (1, 0))
        self.assertEqual(movement("It drifted.", "0"), (0, 0))

    def test_no_duration_in_prompt(self):
        payload = body(
            {"timeline": [], "question": "How long?", "candidate_elapsed_days": 98765},
            {},
            False,
        )
        self.assertNotIn("98765", str(payload))
        payload = body({"report": "r", "maneuver": "drifted"}, {"r": "data"}, True)
        self.assertNotIn('maneuver":', payload["messages"][1]["content"])
