"""Boundary tests with compiled Lean and no inference endpoint."""

import unittest

from dual_graph import gate
from promotion import claim, record
from semantic_controls import cases
from semantic_gate import identity, request
from semantic_infer import body, candidates
from semantic_read import policies


class SemanticsTest(unittest.TestCase):
    def setUp(self):
        self.r, self.k, self.x, self.a, self.menu, self.text, self.earlier = next(
            cases()
        )
        self.valid = request(self.x, self.a, self.menu, self.text, "EA")

    def test_qualified(self):
        # Even erroneous exact votes cannot override these literal qualifications.
        with gate("semantics") as check:
            q = [
                request(x, a, menu, t, "EA")
                for role, key, x, a, menu, t, _ in cases()
                if key == "A" and role in "ULTDAX"
            ]
            self.assertEqual(len(q), 6)
            self.assertEqual(check(q), [["X", True]] * 6)
            self.assertEqual(
                check([self.valid | {"role": v} for v in "EULTDAWX?"]),
                [[v, True] for v in "EULTDAXXX"],
            )

    def test_link_guards(self):
        prev = self.valid["history"][0]
        bad = [
            {"choice": "X"},
            {"choice": "N"},
            {"choice": "R"},
            {"index": "B"},
            {"witness": False},
            {"separate": True},
            {"history": []},
            {"history": [prev] * 3},
        ]
        bad.extend(
            {"history": [prev | p]}
            for p in [
                {"scope": "elsewhere"},
                {"turn": 3},
                {"turn": 4},
                {"source": "e3.0"},
                {"anchored": False},
            ]
        )
        with gate("semantics") as check:
            self.assertEqual(
                check([self.valid | p for p in bad]), [["E", False]] * len(bad)
            )
            self.assertEqual(
                check(
                    [
                        self.valid | {"numeric": False},
                        self.valid
                        | {"current": self.valid["current"] | {"anchored": False}},
                    ]
                ),
                [["X", False]] * 2,
            )
        other = self.x | {"phrase": "north relay bz21", "topic": "B"}
        self.assertTrue(identity(self.x, other)[1])
        self.assertTrue(identity(self.x, self.x | {"topic": "new"})[1])

    def test_menu_has_no_future_or_same_turn(self):
        rows = []
        for i in range(1, 7):
            x = record("scope", "same", f"e{i}.0", i, "My test bike", "test bike", True)
            rows.append((x, claim(x["source"], "cost", "$", "30", explicit=True)))
        rows.insert(5, (rows[4][0] | {"source": "e5.2"}, rows[4][1]))
        quotes = {x["source"]: "My test bike" for x, _ in rows}
        proposals = list(candidates(rows, quotes))
        self.assertEqual(proposals[0][2], {})
        self.assertEqual([p["turn"] for p in proposals[5][2]["A"]], [3, 4])
        self.assertTrue(
            all(
                p["turn"] < x["turn"]
                for x, _, menu, _ in proposals
                for group in menu.values()
                for p in group
            )
        )
        payload = body({"model_alias": "fixture"}, self.a, self.text, self.earlier)
        self.assertEqual(payload["grammar"], "root ::= [EULTDAWX] [ABRNX]")
        self.assertEqual(len(payload["messages"]), 2)
        self.assertEqual(payload["messages"][1]["content"].count("CURRENT"), 1)

    def test_single_hop_with_frozen_direct_positions(self):
        graph = {
            "roles": {"e1.0": "E", "e4.0": "E", "e6.0": "E"},
            "linked": [["e2.0", "e4.0"], ["e4.0", "e5.0"]],
            "proposals": [["e2.0", "e4.0"], ["e4.0", "e5.0"], ["e1.0", "e6.0"]],
        }
        arms = policies(
            graph,
            {"e1.0", "e2.0"},
            ["e1.0"],
            ["e2.0", "e3.0"],
            lambda k: 1 if k == "e2.0" else 0,
        )
        self.assertEqual(arms["identity_link"], ["e2.0", "e3.0", "e4.0"])
        self.assertEqual(arms["semantic_joint"], ["e2.0", "e4.0", "e3.0"])
        self.assertEqual(arms["unfiltered_meaning"], ["e2.0", "e4.0", "e6.0", "e3.0"])
        self.assertEqual(arms["meaning"], ["e2.0", "e3.0"])
        self.assertTrue(
            all("e5.0" not in order and "e1.0" not in order for order in arms.values())
        )
