"""Synthetic probes using new subjects. No benchmark text."""

import unittest

from activity import annotate, candidates, protect, roles
from grade_measures import observed, occurrences, tokens
from measured_spans import tokenize


def fixture(*phrases):
    start = 0
    rows = []
    for phrase in phrases:
        rows.append([start, start + len(phrase), phrase, "", False, []])
        start += len(phrase) + 1
    return {"u1": rows}, {"u1": [tokenize(t) for t in phrases]}


def propose(text, other, q):
    bank, obs = fixture(text, other)
    return candidates(
        bank, {"u1": []}, obs, [["u1", 0, 0, len(text)]], q, {}, {"u1": 1}
    )


class Extract(unittest.TestCase):
    def test_two_activities(self):
        text = "I painted for 4 hours and charged $88."
        a, b = tokenize(text)
        self.assertEqual(a[2:4], ["s@3600", "4"])
        self.assertEqual(b[2:4], ["dollar@1", "88"])
        self.assertFalse(set(a[4]) & set(b[4]))
        self.assertEqual(text[b[0] : b[1]], "$88")

    def test_units_and_count(self):
        self.assertNotEqual(tokens(["5 hours"]), tokens(["5 days"]))
        self.assertNotEqual(tokens(["5 days"]), tokens(["5 km"]))
        self.assertEqual(tokens(["3 users"]), {("count-users", "3")})
        self.assertEqual(tokens(["4 GB"]), tokens(["4gb"]))
        self.assertNotEqual(tokens(["4 GB"]), tokens(["4 MB"]))
        self.assertEqual(tokens(["$42,000"]), {("dollar@1", "42000")})
        self.assertEqual(tokens(["15 percent"]), tokens(["15%"]))
        self.assertEqual(tokens(["7 hr"]), tokens(["7 hours"]))

    def test_partial_time(self):
        self.assertEqual(tokens(["June 7"]), {("calendar", "?-6-7")})
        self.assertNotEqual(tokens(["June 7"]), tokens(["June 7, 2025"]))
        self.assertFalse(tokens(["April 31", "32nd", "no plate", "8,30"]))
        self.assertEqual(tokens(["11:30 am"]), {("clock", "11:30am")})

    def test_identifier(self):
        self.assertEqual(
            tokens(["Serial W92.", "First character B.", "Ends in 56."]),
            {("identifier", "W92"), ("identifier", "B"), ("identifier", "56")},
        )
        self.assertNotIn(("identifier", "56"), tokens(["56 dollars"]))

    def test_qualified_literal(self):
        bank, obs = fixture("🚲 It might cost £23.")
        bank["u1"][0][4] = True
        (rec,) = annotate(bank, obs, "u1", 0)
        self.assertEqual(rec["Raw"], "£23")
        self.assertTrue(rec["Qualified"])
        self.assertEqual(rec["Start"], 16)


class Retrieval(unittest.TestCase):
    def test_changed_value_same_unit(self):
        self.assertTrue(
            propose("The rent was $420.", "The rent rose to $450.", "What is the rent?")
        )
        self.assertFalse(
            propose("The rent was $420.", "The rent is $420.", "What is the rent?")
        )

    def test_complements(self):
        choices = propose(
            "The repair took 3 days.",
            "It cost $75.",
            "How long did the repair take and what did it cost?",
        )
        self.assertEqual(choices["u1"][:2], (0, 1))
        self.assertFalse(
            propose(
                "The roof is repaired.",
                "The printer has 4 GB.",
                "Who worked on the roof?",
            )
        )
        q = "What did I choose for storage?"
        self.assertIn("bytes", roles(q))
        self.assertTrue(propose("The server is installed.", "I chose 64 GB.", q))

    def test_hold_visible_clipped_source(self):
        bank, obs = fixture("The job took 12 hours.")
        self.assertTrue(protect(obs, [["u1", 0, 0, 15]]))
        self.assertFalse(protect(obs, [["u1", 0, 0, 5]]))
        records = list(occurrences(bank, obs, {"u1"}))
        seen, _, _ = observed(records, {"u1": [(0, 15, "The job took 12")]}, set())
        self.assertFalse(seen)

    def test_evidence_from_same_assertion(self):
        bank, obs = fixture("Mara left.", "The ride took 2 hours.")
        bank["u1"][1][4] = True
        recs = list(occurrences(bank, obs, {"u1"}))
        seen, _, _ = observed(recs, {"u2": [(0, 100, "other chat")]}, set())
        self.assertFalse(seen)
        seen, near, clear = observed(
            recs, {"u1": [(11, 33, bank["u1"][1][2])]}, {"ride"}
        )
        self.assertEqual(seen, {("s@3600", "2")})
        self.assertEqual(near, seen)
        self.assertFalse(clear)
