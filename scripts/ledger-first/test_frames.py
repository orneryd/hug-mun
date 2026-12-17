"""Exercise the compiled Lean gate with valid and adversarial parser inputs."""

import unittest
from copy import deepcopy

from event_frames import classifier, propose
from frame_reader import compare


def sample(q="Coverage for the module is 50%.", target="the module"):
    return propose(
        "demo",
        {
            "src": 1,
            "start": 0,
            "mode": "report",
            "action": "be",
            "actor": "Coverage",
            "target": target,
        },
        q,
    )


class TestFrames(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        context = classifier()
        cls.gate = staticmethod(context.__enter__())
        cls.addClassCleanup(context.__exit__, None, None, None)

    def test_grounding(self):
        p = sample()
        [valid] = self.gate([p])
        self.assertEqual(
            valid,
            {
                "subject": "the module",
                "category": "coverage",
                "measurement": True,
                "scope": "demo",
                "unit": "%",
                "role": "scope",
            },
        )
        bad = []
        for part in ("property", "subject", "value", "unit"):
            for field, value in (("text", ""), ("text", "forged"), ("lo", 99999)):
                other = deepcopy(p)
                other[part][field] = value
                bad.append(other)
        for field, value in (
            ("role", "invented"),
            ("scope", ""),
            ("source", ""),
            ("mode", "modal"),
            ("mode", "negative"),
            ("mode", "question"),
            ("quantities", 2),
            ("quantities", 0),
            ("numeric", False),
            ("property", p["subject"]),
            ("unit", p["value"]),
        ):
            bad.append({**p, field: value})
        self.assertEqual(self.gate(bad), [None] * len(bad))

    def test_scope_and_ambiguity(self):
        cases = [
            sample(),
            sample("Coverage for the module is 91%."),
            sample("Coverage for the package is 50%."),
            sample("Accuracy for the module is 50%."),
            sample("Coverage for the module is 50 percent."),
            sample("Coverage for the module is 50% to 75%."),
            sample("Coverage is 50%.", ""),
            {**sample(), "scope": "elsewhere"},
        ]
        got = self.gate(cases)
        self.assertEqual(got[0], got[1])
        self.assertEqual(got[5:7], [None, None])
        self.assertEqual(len({tuple(sorted(v.items())) for v in got if v}), 5)

    def test_role_family_unicode(self):
        p = sample("🚲 I repaired my bike.", "my bike")
        p.update(action="repair", role="target")
        entries = [
            p,
            {**p, "action": "fix"},
            {**p, "action": "buy"},
            {**p, "role": "actor"},
            {**p, "action": ""},
        ]
        result = self.gate(entries)
        self.assertEqual(result[0]["category"], "repair")
        self.assertEqual(result[0], result[1])
        self.assertNotEqual(result[0], result[2])
        self.assertNotEqual(result[0], result[3])
        self.assertIsNone(result[4])

    def test_split_overrides_new_hop(self):
        def row(i):
            return {
                "Turn": i,
                "Quote": "my bike",
                "ID": f"e{i}.0",
                "Offset": 0,
                "Earlier": "",
                "Later": "",
                "Previous": "",
                "Next": "",
            }

        graph = {"e1.0": row(1), "e2.0": row(2)}
        event = {
            "e1.0": {**row(1), "Later": "e2.0"},
            "e2.0": {**row(2), "Earlier": "e1.0"},
        }
        for groups, want in (
            ({}, ["e2.0"]),
            ({"e1.0": ["bike", "a"], "e2.0": ["bike", "b"]}, []),
        ):
            _, out = compare(
                (graph, graph, graph, groups), {"event": event}, [[1, 0]], "bike"
            )
            self.assertEqual(out["event"], (["e1.0"], want))
            self.assertEqual(out["split"], (["e1.0"], []))
