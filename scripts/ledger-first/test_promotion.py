"""Test the compiled admission program and its use at the retrieval boundary."""

import unittest

from dual_graph import gate
from promotion import claim, record, request
from promotion_read import policies


def example(turn, text, value="fixed", key="bike-1", day=20, basis="exact", until=None):
    source = f"e{turn}.0"
    r = record("s", "bikes", source, turn, text, "red bike", True)
    c = claim(
        source,
        "status",
        "state",
        value,
        subject=key,
        explicit=True,
        until=until,
        day=day,
        basis=basis,
    )
    return r, c


class PromotionTest(unittest.TestCase):
    def setUp(self):
        self.a = example(1, "My red bike was fixed.")
        self.b = example(2, "They fixed my red bike.")

    def test_scope_and_source(self):
        r, c = self.b
        patches = [
            {"scope": "other"},
            {"topic": "t"},
            {"turn": 1},
            {"turn": 4},
            {"anchored": False},
            {"specific": False},
            {"passage": self.a[0]["passage"]},
            {"source": self.a[0]["source"]},
            {"phrase": "blue bike"},
        ]
        with gate("promotion") as check:
            self.assertEqual(
                check([request(self.a, (r | patch, c), 2) for patch in patches]),
                [[False] * 3] * len(patches),
            )

    def test_slot_and_qualifiers(self):
        r, c = self.b
        patches = [
            {"day": 21},
            {"basis": "goal"},
            {"basis": "under"},
            {"basis": "change"},
            {"basis": "approx"},
            {"subject": ""},
            {"subject": "bike-2"},
        ]
        with gate("promotion") as check:
            self.assertEqual(
                check([request(self.a, (r, c | patch), 2) for patch in patches]),
                [[True, True, False]] * len(patches),
            )

    def test_binding(self):
        r, c = self.b
        patches = [
            {"unit": "USD"},
            {"field": "other"},
            {"value": "broken"},
            {"untilTurn": 2},
            {"source": "ghost"},
            {"explicitValue": False},
        ]
        with gate("promotion") as check:
            self.assertEqual(
                check([request(self.a, (r, c | patch), 2) for patch in patches]),
                [[True, False, False]] * len(patches),
            )
            conflict = c | {"value": "broken", "untilTurn": 4}
            self.assertEqual(
                check([request(self.a, self.b, t, [conflict]) for t in [2, 3, 4]]),
                [[True, True, x] for x in [False, False, True]],
            )

    def test_associations(self):
        broad = ["a", "b", "c", "d"]
        result = policies(broad, ["b"], {"c", "d"}, lambda k: int(k != "d"))
        self.assertEqual(result["layered"], ["c", "a", "b", "d"])
        self.assertEqual(result["verified_expansion"], ["b", "c", "d"])
        self.assertEqual(result["priority"], ["c", "d", "a", "b"])
        self.assertEqual(broad, ["a", "b", "c", "d"])
