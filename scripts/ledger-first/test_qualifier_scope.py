import unittest
from itertools import product
from pathlib import Path

from claim_links import valid
from contradiction import canon
from qualifier_scope import admit, attach, free, reading, verify
from scope_luna import controls
from scope_trial import sighting


class ScopeTests(unittest.TestCase):
    def test_field_separation(self):
        pairs = []
        for field, ok in product(range(5), (False, True)):
            r = reading(True, [{"target": field, "witnessed": ok}])
            self.assertEqual(free(1, r), ok and field in (2, 3))
            self.assertEqual(free(2, r), ok and field in (1, 3))
            self.assertEqual(admit(r), ok and field == 3)
            pairs.append([r, reading(True, [], False, True)])
        verify(pairs)

    def test_unsupported_detachment(self):
        _, words, c = next(
            controls(Path(__file__).resolve().parents[2] / "notes/ai-generated")
        )
        cue = words.index("might") + 1
        for governor, accepted in [
            (0, False),
            (c["action"], False),
            (words.index("sell") + 1, True),
        ]:
            model = {
                "lo": 1,
                "hi": len(words),
                "action": "clear",
                "date": "clear",
                "modifiers": [{"target": "other", "cue": cue, "governor": governor}],
            }
            choices, _, _ = attach(words, c, canon("repaired"), model)
            self.assertEqual(valid(choices["both"]), accepted)
        for k, v in [
            ("action", "denied"),
            ("date", "unknown"),
            ("lo", 0),
            ("hi", c["action"]),
        ]:
            choices, _, _ = attach(words, c, canon("repaired"), model | {k: v})
            self.assertFalse(valid(choices["luna"]))

    def test_overbroad_occurrence(self):
        for key, words, c in controls(
            Path(__file__).resolve().parents[2] / "notes/ai-generated"
        ):
            choices, _, _ = attach(words, c, canon("repaired"), {})
            self.assertEqual(
                valid(choices["boundary"]), int(key) % 2 == 1 and key != "11", key
            )
            self.assertFalse(valid(choices["both"]))

    def test_fields_cannot_promote_prior_uncertainty(self):
        c = {"first": {"clear": True}, "second": {"clear": False}, "siteCertain": True}
        props = {
            "site": "clear",
            "first": "uncertain",
            "second": "clear",
            "description": "unknown",
        }
        r = sighting(c, props)
        self.assertTrue(r["siteCertain"])
        self.assertFalse(r["first"]["clear"])
        self.assertFalse(r["second"]["clear"])
        self.assertTrue(c["first"]["clear"])
        self.assertFalse(sighting(c, {})["siteCertain"])
