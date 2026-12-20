import unittest

from choice_ingest import split
from claim_scope import classify, clock_scope, effective, select
from field_retain import mentions


def labels(text):
    dates = [[y, m, d] for a, b, m, d, y in mentions(text)]
    return [(k, flag) for _, _, k, flag in classify(text, dates, True)]


class Scope(unittest.TestCase):
    def test_action_and_deadline(self):
        line = "I finished testing on February 1, 2024 before the deadline of February 8, 2024."
        self.assertEqual(labels(line), [("O", False), ("D", False)])
        x = next(split(1, line))
        rows = classify(x["text"], [v[:3] for v in x["dates"]], x["blocked"])
        self.assertEqual(len(rows), 2)
        self.assertEqual(select("O", effective(x, rows, "unique"), True), 0)
        self.assertEqual(select("D", effective(x, rows, "unique"), True), 1)
        self.assertIsNone(select("O", effective(x, rows, "both"), False))
        self.assertIsNone(select("O", effective(x, rows, "baseline"), False))

    def test_bounds(self):
        for word in ["before", "after", "since", "as of", "until", "from"]:
            self.assertEqual(
                classify("I finished " + word + " May 4.", [[0, 5, 4]], False)[0][2],
                "B",
            )
        self.assertEqual(
            classify("I finished by May 4.", [[0, 5, 4]], False)[0][2], "D"
        )
        self.assertEqual(
            labels("I completed the job on May 4 before the deadline."), [("O", False)]
        )
        self.assertEqual(
            labels("I completed the job on May 4 after the deadline."), [("O", False)]
        )

    def test_question(self):
        self.assertEqual(
            labels("I completed testing on May 4, what comes next?"), [("O", False)]
        )
        for text in [
            "Did I complete testing on May 4?",
            "I completed testing on May 4?",
            "What if I finish on May 4?",
            "I never finished on May 4.",
            "I finished on May 4 or May 5.",
            "I heard I finished on May 4.",
            "I finished on May 4 before the deadline, correction May 7.",
            "I might have finished on May 4 before the deadline.",
        ]:
            self.assertTrue(all(block for k, block in labels(text)), text)

    def test_roles(self):
        for text, want in [
            ("I will attend on May 4.", "S"),
            ("The payment is due May 4.", "D"),
            ("I completed repairs on May 4.", "O"),
            ("I scheduled pickup for May 4.", "S"),
        ]:
            self.assertEqual(classify(text, [[0, 5, 4]], False)[0][2:], (want, False))
        self.assertEqual(
            classify("I finished on May 4.", [[0, 5, 4]], True)[0][3], True
        )
        self.assertEqual(classify("I finished on May 4.", [[0, 5, 5]], False), [])
        self.assertEqual(
            labels("I finished on May 4 and May 5."), [("O", True), ("O", True)]
        )

    def test_unique(self):
        for seq in (
            [],
            [("S", False)],
            [("O", True)],
            [("O", False), ("O", False)],
            [("B", False)],
        ):
            self.assertIsNone(select("O", seq, True))
        self.assertIsNone(select("", [("O", False)], True))
        self.assertEqual(select("S", [("D", False), ("S", False)], True), 1)

    def test_clock(self):
        for x in (
            "Someone said it was 9:12 PM. Correction to the time.",
            "I heard 9:12 PM.",
            "Around 9:12 PM. Clear plate.",
            "9:12 PM. Actually at 9:13 PM.",
        ):
            self.assertIsNone(clock_scope(x, 1260, 15, False, True)[1])
        text = "At 9:12 PM a van passed me. I was unsure of the plate."
        self.assertIsNone(clock_scope(text, 1260, 15, False, False)[1])
        self.assertEqual(clock_scope(text, 1260, 15, False, True), ("selected", 12))

    def test_detached_uncertainty(self):
        for line in [
            "I finished on May 4 before the deadline?",
            "I finished on May 4 before the deadline, maybe.",
        ]:
            self.assertTrue(labels(line)[0][1])
        self.assertTrue(
            classify(
                "I finished on May 4 before the deadline.",
                [[0, 5, 4]],
                True,
                "If you believe me, ",
            )[0][3]
        )

    def test_literal_time_is_not_verified(self):
        from claim_scope_mentions import literal_clock

        report = "Near the park around 9:06 PM a van passed."
        self.assertEqual(literal_clock(report, 1260, 8, False), ("selected", 6))
        self.assertEqual(clock_scope(report, 1260, 8, False, True), ("qualified", None))
        self.assertEqual(
            literal_clock("I heard 9:06 PM.", 1260, 8, False), ("relay", None)
        )
        self.assertEqual(
            literal_clock("9:06 PM or 9:07 PM.", 1260, 8, False), ("conflict", None)
        )
