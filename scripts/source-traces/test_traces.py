"""Synthetic assertions only. No dataset or answer keys required."""

import unittest

from field_guard import checked
from lineage import admit, probe
from scoped import scope

OBS = "A green bicycle crossed Cedar Bridge at 07:12."
QUOTE = f'The earlier note reads: "{OBS}"'


class TestSource(unittest.TestCase):
    def test_observation(self):
        for text in (
            OBS,
            "I independently observed " + OBS,
            "Correction: " + OBS,
            "Can you summarize this? " + OBS,
            "Summary software processed " + OBS,
        ):
            with self.subTest(text=text):
                self.assertIsNone(admit(scope(text), {"A": OBS}))
                self.assertFalse(checked(text, OBS))

    def test_tie(self):
        self.assertEqual(admit(scope(QUOTE), {"A": OBS}), "A")
        self.assertIsNone(admit(scope(QUOTE), {"A": OBS, "B": OBS}))

    def test_scope(self):
        text = QUOTE + " I also saw a rider."
        self.assertTrue(scope(text).own)
        self.assertEqual(scope(text).focus, OBS)
        self.assertTrue(checked(text, OBS))
        self.assertTrue(
            checked("In summary: A green bicycle crossed Cedar Bridge.", OBS)
        )
        self.assertFalse(checked("I was told " + OBS + " At 19:53.", OBS))

    def test_alterations(self):
        for text in (
            QUOTE.replace("07:12", "07:13"),
            QUOTE.replace("green", "white"),
            QUOTE.replace("crossed", "never crossed"),
            QUOTE.replace("The earlier note reads", "Mara said"),
            QUOTE + " I saw 3 riders.",
        ):
            with self.subTest(text=text):
                self.assertFalse(checked(text, OBS))

    def test_cut(self):
        def execute(data):
            self.assertEqual(data["Links"], [["incoming", "A"]])
            self.assertEqual([r["ID"] for r in data["Reports"]], ["A", "incoming"])
            return {"Live": data["Links"], "Flat": ["A"], "Joint": ["incoming", "A"]}

        history = {"A": (1, OBS), "B": (2, OBS), "C": (3, OBS)}
        self.assertEqual(probe(execute, history, QUOTE, 2, scope)["guarded"], "A")
        self.assertIsNone(probe(execute, history, QUOTE, 1, scope)["guarded"])
