"""Constructed contrasts. Dates are masked and manually supplied."""

import unittest
from dataclasses import replace

from fact_times import (
    DUE,
    OCCURRED,
    REPORTED,
    SCHEDULED,
    classify,
    evaluate,
    history,
    read_claim,
    supports,
    verify,
)


def example():
    a = {
        "scope": "case",
        "slot": 1,
        "role": DUE,
        "requested": DUE,
        "value": 110,
        "since": 3,
        "supported": True,
        "unique": True,
    }
    b = a | {"slot": 2, "value": 103, "since": 6}
    return {
        "a": a,
        "b": b,
        "revision": True,
        "parent": 1,
        "child": 2,
        "sameSubject": True,
        "cut": 6,
        "duration": True,
    }


def cases():
    r = example()
    bad = [
        {"cut": 5},
        {"child": 1},
        {"parent": 0},
        {"sameSubject": False},
        {"duration": False},
    ]
    for patch in [
        {"requested": OCCURRED},
        {"value": 0},
        {"unique": False},
        {"supported": False},
        {"role": SCHEDULED, "requested": SCHEDULED},
        {"scope": "other"},
        {"slot": 1},
        {"since": 2},
    ]:
        bad.append({"b": r["b"] | patch})
    return [r] + [r | p for p in bad]


class FactTimesTest(unittest.TestCase):
    def test_roles(self):
        tests = cases()
        self.assertEqual(
            [evaluate(x)[2] for x in tests], [7] + [None] * (len(tests) - 1)
        )
        # Include a positive mixed interval and a missing observation.
        r = example()
        mixed = r | {
            "revision": False,
            "a": r["a"] | {"role": OCCURRED, "requested": OCCURRED},
        }
        self.assertEqual(evaluate(mixed)[2], 7)
        self.assertIsNone(evaluate(mixed | {"a": mixed["a"] | {"value": 0}})[2])
        reverse = mixed | {"a": mixed["b"], "b": mixed["a"]}
        self.assertEqual(evaluate(reverse)[2], 7)
        verify([*tests, mixed, reverse])

    def test_masks(self):
        for s in [
            "Mara booked repairs for TARGET",
            "The class is scheduled for TARGET",
        ]:
            claim = read_claim(s.split(), 1, 1, 32)
            self.assertEqual(claim.role, SCHEDULED)
            self.assertFalse(
                supports(classify("when Mara actually attended the class"), claim)
            )
        for s in [
            "If repairs are due on TARGET",
            "The class was not scheduled for TARGET",
            "Is the deadline TARGET ?",
            "The meeting scheduled for TARGET was cancelled",
            "I want to move the deadline to TARGET",
            "The repairs are due on TARGET or OTHER",
        ]:
            self.assertIsNone(read_claim(s.split(), 1, 1, 1), s)
        self.assertEqual(classify("when I reported the delay").role, REPORTED)
        self.assertEqual(classify("the feedback deadline").role, DUE)

    def test_revision(self):
        a = read_claim(["The", "first", "draft", "deadline", "is", "TARGET"], 1, 3, 40)
        b = read_claim(
            ["The", "updated", "draft", "deadline", "is", "TARGET"], 2, 8, 33
        )
        self.assertTrue(supports(classify("deadline for first draft"), a))
        self.assertEqual(history([b, a]), {2: 1})
        self.assertEqual(history([a, replace(b, turn=3)]), {})
        self.assertEqual(history([a, replace(b, order="second")]), {})
        self.assertEqual(history([a, replace(b, value=0)]), {})
        self.assertEqual(history([a, replace(a, uid=3, order="second"), b]), {})
        self.assertEqual(history([a, replace(b, role=SCHEDULED)]), {})
        self.assertEqual(history([a, replace(b, revision=False)]), {})
        c = replace(b, uid=3, value=45, turn=11)
        self.assertEqual(history([c, b, a]), {2: 1, 3: 2})

    def test_proposed_or_original(self):
        for text in (
            "The team wants the draft deadline moved to TARGET",
            "Mara requested a design deadline of TARGET",
            "We hope the review deadline is TARGET",
            "The inspection deadline is TARGET pending approval",
        ):
            self.assertIsNone(read_claim(text.split(), 1, 1, 30), text)
        q = classify("original essay deadline")
        self.assertTrue(
            supports(
                q,
                read_claim(
                    ["The", "original", "essay", "deadline", "is", "TARGET"], 1, 1, 30
                ),
            )
        )
        self.assertFalse(
            supports(
                q,
                read_claim(
                    ["The", "revised", "essay", "deadline", "is", "TARGET"], 2, 2, 20
                ),
            )
        )
