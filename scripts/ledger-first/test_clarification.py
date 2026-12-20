"""Boundary and ambiguous-event checks with no dataset labels."""

import unittest
from types import SimpleNamespace

from clarification import anchored, controls, verify
from clarification_trial import Study, grouped, inspect_pair


class Clarifications(unittest.TestCase):
    def test_history(self):
        tests = []
        self.assertEqual(len(controls(tests)), 17)
        verify(tests)

    def test_pronoun(self):
        desc = {"identifier": set(), "order": set()}
        self.assertFalse(anchored(desc, desc, ["It", "was", "TARGET"], 1))
        same = ["I", "returned", "to", "that", "same", "shop", "on", "TARGET"]
        self.assertTrue(anchored(desc, desc, same, 1))
        self.assertFalse(anchored(desc, desc, same, 2))
        self.assertFalse(
            anchored(
                desc, desc, ["The", "same", "bike", ".", "I", "left", "on", "TARGET"], 1
            )
        )
        first = desc | {"order": {1}}
        self.assertTrue(anchored(first, first, same, 2))
        self.assertFalse(anchored(first, desc | {"order": {2}}, same, 2))

    def test_group(self):
        pair = {"day_match": 1, "grounded": 1, "same": 1, "anchor": 1}
        self.assertFalse(grouped([], "both"))
        self.assertFalse(grouped([pair], "prior"))
        for k in pair:
            self.assertFalse(grouped([pair, pair | {k: 0}], "both"))
        self.assertTrue(grouped([pair], "both"))
        self.assertTrue(grouped([pair | {"same": 0}], "turn"))
        self.assertTrue(grouped([pair | {"anchor": 0}], "wording"))
        self.assertFalse(grouped([pair | {"same": 0}], "wording"))

    def test_interleaved_endpoints(self):
        study = Study.__new__(Study)
        study.groups, study.counts, study.patches, study.names, study.pairs = (
            {},
            [],
            [],
            {"": 0},
            [],
        )
        a = {
            "identifier": set(),
            "order": {1},
            "action": "run",
            "theme": {"race"},
            "actor": set(),
            "place": set(),
            "person": set(),
        }
        claim = {
            "claim": 1,
            "stated": True,
            "anchored": True,
            "cue": True,
            "aligned": True,
        }
        g = {"unique": False, "asked": 1}
        bank = {
            i: SimpleNamespace(
                turn=i,
                words=["I", "ran", "on", "TARGET"],
                src={"condition": False, "day": 601, "year": 2026, "wording": "I ran"},
            )
            for i in (1, 2)
        }

        def check(k, arm):
            return study.narrow(
                "test",
                k,
                arm,
                1 if k == "a" else 0,
                g,
                bank,
                {1, 2} if k == "a" else set(),
                {1: a, 2: a},
                {1: [claim], 2: [claim]},
                {1: 1, 2: 2},
            )

        self.assertFalse(check("a", "prior"))
        self.assertFalse(check("b", "prior"))
        self.assertTrue(check("a", "both"))
        self.assertFalse(check("b", "both"))

    def test_field(self):
        def item(t, y, day, text):
            return SimpleNamespace(
                turn=t, words=text.split(), src={"day": day, "year": y, "wording": text}
            )

        first = "I finished my first race on TARGET"
        later = "I finished that same race on TARGET"
        bank = {1: item(1, 0, 601, first), 2: item(3, 2026, 601, later)}
        desc = {i: {"identifier": set(), "order": set()} for i in bank}
        tests = []

        def status(n=1, direct=True):
            return inspect_pair(1, 2, bank, desc, lambda i: direct, {"": 0}, n, tests)[
                "status"
            ]

        self.assertEqual(status(), 1)
        self.assertEqual(status(2), 0)
        self.assertEqual(status(direct=False), 0)
        bank[1].src["year"] = 2025
        self.assertEqual(status(), 3)
        bank[1].src["year"] = 2026
        self.assertEqual(status(), 2)
        bank[2].src["day"] = 602
        self.assertEqual(status(), 0)
        bank[2] = item(3, 2026, 601, "They said I finished that same race on TARGET")
        self.assertEqual(status(), 0)
        verify(tests)
