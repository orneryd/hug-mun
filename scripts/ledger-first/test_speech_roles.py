import unittest
from itertools import product

from speech_calendar import broader
from speech_roles import parts, project, promote
from speech_trial import report_fields, split_tail, verify


def record(window, year=0):
    return {"window": window, "day": 4, "month": 5, "year": year, "attached": ""}


class SpeechTests(unittest.TestCase):
    def test_assertion_followed_by_question(self):
        span, methods, x, meta = project(
            record("Mara picked up my bike on TARGET , was that too soon ?")
        )
        self.assertEqual(span, "Mara picked up my bike on TARGET")
        self.assertEqual(meta["speech"], "assertion")
        self.assertEqual(methods["fields"], {1})
        self.assertEqual((x["year"], x["actor"], x["action"]), (0, 1, 2))
        self.assertFalse(x["question"])

    def test_no_transfer(self):
        for s in [
            "Did Mara pick up my bike on TARGET ?",
            "If I left on TARGET , would I arrive on time ?",
            "I never paid on TARGET .",
            "I might have paid on TARGET .",
            "I paid around TARGET .",
            "She fixed the lock by TARGET .",
            "I heard she might have paid on TARGET .",
        ]:
            with self.subTest(s=s):
                self.assertFalse(project(record(s))[1]["fields"])
        for s in ["TARGET TARGET", "I left yesterday"]:
            with self.assertRaises(ValueError):
                parts(s)
        for body, role in [
            ("Mara will pick up the bike on TARGET .", 4),
            ("Repairs are due by TARGET .", 5),
        ]:
            self.assertEqual(project(record(body))[1]["fields"], {role})

    def test_year_is_local(self):
        a = project(record("I paid on OTHER . She fixed it on TARGET ."))
        b = project(record("I paid on OTHER . She fixed it on TARGET .", 2025))
        self.assertEqual(a[1], b[1])
        self.assertEqual(a[1]["fields"], {1})
        self.assertEqual(a[2]["actor"], 0)
        self.assertEqual((a[2]["year"], b[2]["year"]), (0, 2025))
        with self.assertRaises(ValueError):
            project(record("Mara paid on TARGET .") | {"day": 32})

    def test_flags(self):
        cases = []
        keys = (
            "question",
            "uncertain",
            "denied",
            "intent",
            "deadline",
            "qualified",
            "local",
        )
        for i, (kind, flags, vote) in enumerate(
            product(range(6), product([False, True], repeat=7), [False, True])
        ):
            x = dict(zip(keys, flags, strict=True)) | {
                "kind": kind,
                "action": int(i % 5 != 0),
                "actor": i % 4,
                "year": 2024 if i % 3 else 0,
            }
            k = promote(x)
            if k in (1, 2, 3):
                self.assertEqual(
                    flags, (False, False, False, False, False, False, True)
                )
                self.assertGreater(x["action"], 0)
            cases.append({"x": x, "vote": vote, "accepted": k if vote or k > 3 else 0})
        self.assertEqual(len(cases), 1536)
        verify(cases)

    def test_qualification(self):
        s = "At 9:10 I saw a car. Plate starts C8. Unsure which car was moving."
        self.assertEqual(report_fields(s, "C8???", "9:10"), ("C8???", "stated"))
        s = "Around 9:10 I saw a car. Plate starts C8 but the glare was bad."
        self.assertEqual(report_fields(s, "C8???", "9:10"), ("?????", "approximate"))
        self.assertEqual(
            report_fields(
                split_tail("Last symbol B, couldn't see the rest."), "????B", ""
            ),
            ("????B", "unknown"),
        )
        self.assertEqual(
            report_fields("Was it at 9:10?", "?????", "9:10")[1], "unknown"
        )

    def test_parser(self):
        for prefix in (
            "LLM response should mention",
            "LLM response should state",
            "Response should mention",
        ):
            self.assertEqual(broader(prefix + ": 2 weeks and 1 day"), 15)
            self.assertEqual(broader(prefix + ": 0 days"), 0)
            for invalid in (
                "one month",
                "13 days later",
                "approximately 12 days",
                "1 year",
                "9 hours",
            ):
                self.assertIsNone(broader(prefix + ": " + invalid))
