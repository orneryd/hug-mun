import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from joint_refs import hide, pairs, rank
from joint_trial import probes
from leads_luna import body, dispatch, identity
from leads_trial import certify, check, scheduled_end


class LeadTest(unittest.TestCase):
    def test_calendar(self):
        ref = "finish garage renovations"
        self.assertEqual(
            scheduled_end("- **Feb 5 - Feb 29, 2024:** Garage renovations", ref),
            date(2024, 2, 29).toordinal(),
        )
        for line in [
            "Feb 5 - Feb 29, 2023: Garage renovations",
            "May 3, 2024 - Apr 12, 2024: Garage renovations",
            "May 3 - May 18: Garage renovations",
            "May 3 - May 18, 2024: Kitchen remodeling",
            "May 3 - May 18, 2024: Garage renovations?",
            "May 3 - May 18, 2024: Garage renovations on May 22, 2024",
        ]:
            self.assertEqual(scheduled_end(line, ref), 0, line)
        self.assertFalse(
            scheduled_end(
                "May 3 - May 18, 2024: Garage renovations", "start garage renovations"
            )
        )

    def test_remainders(self):
        base = next(probes()) | {
            "cleanA": True,
            "cleanB": True,
            "planA": True,
            "planB": True,
        }
        for days in (0, 1, 6, 7, 8, 60, 365, 366):
            full = base | {"dayB": base["dayA"] + days}
            self.assertEqual(certify(full), [True, [days, days // 7, days % 7]])
        for key in ("planA", "planB", "cleanA", "cleanB"):
            self.assertEqual(certify(base | {key: False}), [True, None])
        self.assertEqual(certify(base | {"scopeA": "other"}), [False, None])

    def test_uncertain_still_searchable(self):
        text = {
            1: "I signed the rental agreement on 2024-03-01",
            2: "I collected the garage keys on 2024-03-08",
        }
        refs = ["signed rental agreement", "collected garage keys"]
        items = [
            {"scope": "s", "turn": t, "lo": 0, "hi": len(s), "text": hide(s)}
            for t, s in text.items()
        ]
        a, b = [rank(ref, items) for ref in refs]
        row = {"refs": refs, "left": a, "right": b, "options": pairs(a, b), "vote": 1}
        self.assertEqual(certify(check("s", row, text, False)), [True, [7, 1, 0]])
        text[1] += ", but I might be mistaken."
        self.assertEqual(certify(check("s", row, text, True)), [True, None])

    def test_meter_guard(self):
        payload = body("test", {"one": "two"}, 32)
        self.assertFalse(payload["store"])
        self.assertNotEqual(
            identity(payload), identity(payload | {"instructions": "other"})
        )
        with (
            patch.dict("os.environ", {"ALLOW_LUNA": "no"}),
            self.assertRaises(ValueError),
        ):
            dispatch(Path("."), {}, True)
