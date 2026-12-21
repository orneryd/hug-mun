import unittest

import numpy as np

from controlled import compile_plan, present
from retrieve import fusion, smooth
from topic import parse


class TopicTests(unittest.TestCase):
    def test_preserves_constraints(self):
        text = "Which two bikes did Mara not collect after 2025-06-03 at 10:30? Show one item."
        q = parse(text)
        self.assertEqual(q.original, text)
        self.assertEqual(q.topic, "two bikes Mara not collect after 2025-06-03 10:30")
        self.assertEqual(q.requests, ("Show one item",))
        self.assertEqual(parse("What did I discuss?").topic, "What did I discuss?")
        self.assertEqual(parse("Did I lose 3 items?").requests, ())
        with self.assertRaises(ValueError):
            parse("   ")

    def test_cutoff_and_explicit_ambiguity(self):
        text = "When was report X? Show one item."
        self.assertEqual(compile_plan(text, 3, {})["status"], "resolve_identity")
        visible = {"report x": ["a", "b"]}
        self.assertEqual(compile_plan(text, 3, visible)["alternatives"], ["a", "b"])
        self.assertEqual(
            compile_plan(text + " Instead try B", 3, visible)["status"],
            "clarify_operation",
        )
        with self.assertRaises(ValueError):
            compile_plan(text, -1, visible)

    def test_pair(self):
        visible = {"x": ["b"], "y": ["a"]}
        plan = compile_plan(
            "Compare the reported times of X and Y? Give 1 item.", 3, visible
        )
        self.assertEqual(
            plan,
            {
                "status": "read",
                "params": {"slot": "a/b", "field": "order", "known": 3},
                "reverse": True,
            },
        )
        row = {
            "slot": "a/b",
            "field": "order",
            "since": 3,
            "stop": 4,
            "alternatives": ["-1", "0"],
            "value": None,
        }
        rev = present(plan, row)
        self.assertIsNone(rev["value"])
        self.assertEqual(rev["alternatives"], ["0", "1"])
        self.assertEqual(row["alternatives"], ["-1", "0"])
        for changed in (
            {"stop": 3},
            {"since": 4},
            {"field": "minute"},
            {"slot": "b/a"},
        ):
            with self.assertRaises(AssertionError):
                present(plan, row | changed)
        for alias in ("X", "Z"):
            self.assertEqual(
                compile_plan(
                    "Compare the reported times of X and " + alias + "?", 3, visible
                )["status"],
                "resolve_identity",
            )

    def test_stable_fusion(self):
        a = np.array([1, 0, 2])
        b = np.array([0, 1, 2])
        np.testing.assert_array_equal(fusion(a, b), b)
        np.testing.assert_array_equal(fusion(a, a), a)

    def test_no_smoothing_across_boundary(self):
        np.testing.assert_allclose(
            smooth(np.array([3.0, 0.0, 3.0, 42.0]), np.array([0, 0, 0, 1])),
            [2.0, 1.5, 2.0, 42.0],
        )
