"""Target the ingestion boundary, including failed name and scope guards."""

import unittest

from lifecycle import Calendar, extract, reading
from lifecycle_roles import Roles, parsed_actor, prepare


class TestRecords(unittest.TestCase):
    def test_capitalization(self):
        for phrase in (
            "Hopefully, it works.",
            "Yeah, I agree.",
            "Overall, very nice.",
            "I visited New York.",
        ):
            with self.subTest(phrase=phrase):
                self.assertIsNone(prepare([(1, phrase)], "She arrived.")["candidate"])

    def test_unseen_referent(self):
        raw = "She arrived."
        p = prepare([(1, "I met Nora.")], raw)
        self.assertEqual(p["raw"], raw)
        self.assertEqual(p["span"], [0, 3])
        self.assertEqual(parsed_actor(p, "candidate"), "nora")
        self.assertEqual(parsed_actor(p, "raw"), "she")
        p = prepare([(1, "I met Mara."), (2, "I met Nora.")], raw)
        self.assertIsNone(p["candidate"])
        self.assertEqual(p["nearest"], "nora")
        self.assertIsNone(prepare([(1, "I met Nora.")], 'Sam said, "She arrived."'))

    def test_independent_roles(self):
        g = Roles("trip")
        g.add(1, "Mara and Jo picked up my red bike and she paid for the repair.")
        g.add(2, "By she I meant Mara.")
        g.add(3, "The repair was for my red bike.")
        g.add(4, "Correction: by she I meant Jo.")
        form = g.forms[0]
        self.assertEqual(g.read(form, "payer", 1), ("-", "unknown"))
        self.assertEqual(g.read(form, "payer", 3), ("mara", "explicit"))
        self.assertEqual(g.read(form, "payer", 4), ("jo", "explicit"))
        self.assertEqual(g.read(form, "item", 4), ("red_bike", "explicit"))
        self.assertEqual(
            {e["rel"] for e in g.edges},
            {
                "ACTOR",
                "MEMBER",
                "THEME",
                "PAYER",
                "PAID_FOR",
                "MAY_REFER_TO",
                "POSSIBLY_ABOUT",
                "ADDRESSES",
                "IDENTIFIES",
                "ABOUT",
                "SUPERSEDES",
            },
        )
        self.assertEqual(len({e["source"] for e in g.edges if e["turn"] == 1}), 1)

    def test_schedule(self):
        c = Calendar("trip")
        for i, text in enumerate(
            [
                "On March 1, 2024, I booked my exam for March 5, 2024.",
                "I moved my exam from March 5, 2024 to March 7, 2024.",
                "I cancelled my exam for March 5, 2024.",
                "I attended my exam on March 8, 2024.",
                "I cancelled my exam.",
            ],
            1,
        ):
            c.add(i, text)
        uid = c.events[0]["id"]
        self.assertEqual(reading(c.events, uid, 1)["slot"], "2024-03-05")
        self.assertEqual(reading(c.events, uid, 3)["actual"], "")
        self.assertEqual(reading(c.events, uid, 5)["slot"], "2024-03-07")
        self.assertEqual(reading(c.events, uid, 5)["actual"], "2024-03-08")
        self.assertEqual(c.events[3]["previous"], c.events[1]["id"])
        self.assertIsNone(c.events[2]["state"])
        self.assertIsNone(c.events[4]["state"])
        self.assertIsNone(extract("She cancelled the exam."))
        self.assertIsNone(extract("If I booked my exam for March 5, 2024."))

    def test_earlier_occurrence(self):
        c = Calendar("trip")
        c.add(1, "On March 3, 2024, I booked my exam for March 6, 2024.")
        c.add(2, "I attended my exam on March 1, 2024.")
        self.assertIsNone(c.events[1]["state"])
        self.assertEqual(c.events[1]["value"], "2024-03-01")

    def test_pronoun_edit_preview(self):
        c = Calendar("trip")
        first = "Mara booked the exam for March 5, 2024."
        c.add(1, first)
        sentence = "She moved the exam to March 8, 2024."
        info = prepare([(1, first)], sentence)
        self.assertEqual(info["candidate"], "mara")
        from lifecycle_roles import preview

        changed = preview(c, 2, info)
        self.assertEqual(changed["slot"], "2024-03-08")
        self.assertEqual(c.events[0]["state"]["slot"], "2024-03-05")
        self.assertEqual(len(c.events), 1)
        self.assertIsNone(
            preview(c, 3, prepare([(1, first), (2, "I met Jo.")], sentence))
        )
        self.assertIsNone(
            preview(c, 2, prepare([(1, first)], "She cancelled the interview."))
        )
        self.assertIsNone(
            preview(
                c, 2, prepare([(1, first)], "She cancelled the exam for March 1, 2024.")
            )
        )
