import unittest
from datetime import date

from epoch_ingest import extract
from observation_controls import REPORTS
from observation_trial import ROLES, explicit, hints, infer, probes


class ObservationTests(unittest.TestCase):
    def test_same_day_different_count(self):
        a = next(probes())
        for d, days in [("2024-03-01", 14), ("2025-01-01", 3), ("2024-02-29", 1)]:
            day = date.fromisoformat(d).toordinal()
            row = a | {"day": day, "days": days}
            self.assertEqual(infer(row), [day - days, day])
            self.assertEqual(
                infer(row | {"convention": "inclusive"}), [day - days + 1, day + 1]
            )

    def test_veto(self):
        a = next(probes())
        for role in set(ROLES) - {"E"}:
            self.assertIsNone(infer(a | {"role": role}))
        for k, v in {
            "scope": "",
            "entity": "",
            "day": 0,
            "days": 0,
            "convention": "until",
            "turn": 0,
            "supported": False,
        }.items():
            self.assertIsNone(infer(a | {k: v}), k)
        self.assertEqual(len(list(probes())), 19)

    def test_control_syntax(self):
        for i, text in enumerate(REPORTS):
            r = extract("c", 1, text)
            entity, mode = explicit(text, r)
            self.assertEqual(bool(entity), i < 8, i)
            self.assertEqual(mode != "unknown", i < 8, i)
        for who in ("It", "They", "She", "We"):
            text = REPORTS[0].replace("Atlas", who)
            self.assertEqual(explicit(text, extract("c", 1, text)), ("", "unknown"))

    def test_matched_budget(self):
        for role in ROLES:
            for interval in [None, [100, 114]]:
                left, right = hints(1, 3, "2024-01-01", "two weeks", role, interval)
                self.assertEqual(len(left), len(right))
                self.assertNotEqual(left, right)
                self.assertNotIn("inferred", left)
                self.assertEqual("inferred" in right, bool(interval))
