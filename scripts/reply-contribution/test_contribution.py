import unittest

from contribution import contribution, features, request


class Controls(unittest.TestCase):
    def points(self, q, parent, reply):
        return contribution(request(q), features(parent), features(reply))

    def test_echo(self):
        self.assertEqual(
            self.points("Where is the bike?", "My bike", "Bike bike bike").total(), 0
        )
        self.assertEqual(
            self.points("Which bike?", "I own one", "Bike bike bike").total(), 1
        )

    def test_new_date(self):
        self.assertEqual(
            self.points(
                "When was testing?", "Testing on Monday", "Testing on Monday"
            ).total(),
            0,
        )
        self.assertEqual(
            self.points(
                "When was testing?", "Testing on Monday", "Testing on Tuesday"
            ).total(),
            2,
        )

    def test_short(self):
        p = self.points(
            "When was the bicycle repaired?",
            "Did the mechanic finish my bicycle?",
            "Yes, yesterday afternoon.",
        )
        self.assertEqual(p, (0, True, True))

    def test_unrelated(self):
        self.assertEqual(
            self.points("When was testing?", "Did it rain?", "Yes, yesterday").total(),
            0,
        )

    def test_hedge(self):
        for answer in ["No idea.", "Yes, possibly.", "No worries!"]:
            self.assertFalse(
                self.points("Is the bike fixed?", "Bike fixed?", answer).direct
            )

    def test_not_question(self):
        self.assertFalse(
            self.points("Was the bike fixed?", "Bike fixed.", "Yes").direct
        )

    def test_details(self):
        for q, r in [
            ("What was the bike status?", "Repaired."),
            ("How much for the bike?", "$400"),
            ("Did the bike booking change?", "Rescheduled."),
            ("Is the bike confirmed?", "Unsure."),
        ]:
            self.assertTrue(self.points(q, "My bike", r).detail)

    def test_maximum(self):
        self.assertEqual(
            self.points(
                "When were blue green red yellow bikes sold?",
                "Bikes?",
                "Yes yesterday blue green red yellow",
            ).total(),
            7,
        )
