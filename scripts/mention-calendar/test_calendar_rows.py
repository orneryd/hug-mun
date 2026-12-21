"""Synthetic control tests for assembly before corpus scoring."""

import unittest

import numpy as np

from exchange_reads import nearby
from gaps import anchored
from partition import segments
from rank import fill, group_scores, order


class TestCalendar(unittest.TestCase):
    def test_partition(self):
        self.assertEqual(segments(np.empty((0, 4)), []), [])
        self.assertEqual(segments(np.eye(1), [True]), [0])
        x = np.array([[1, 0]] * 6 + [[0, 1]] * 6, dtype=float)
        self.assertIn(6, segments(x, [False] * 12))
        self.assertIn(1, segments(x, [False, True] + [False] * 10))
        cuts = segments(np.ones((40, 1)), [False] * 40)
        self.assertEqual(cuts, sorted(set(cuts)))
        self.assertLessEqual(max(np.diff(cuts + [40])), 16)

    def test_group_ranking(self):
        groups = [[0, 2], [1, 3, 4]]
        scores = [0.9, 0.1, 0.3, 0.4, 0.2]
        self.assertEqual(
            order(groups, scores, [0.5, 0.6]), ([3, 4, 1, 0, 2], [3, 0, 4, 2, 1])
        )
        self.assertEqual(order([], scores, []), ([], []))
        np.testing.assert_allclose(
            group_scores([[0, 1]], np.eye(2), np.eye(2)), np.ones((2, 1)) / np.sqrt(2)
        )

    def test_collisions_and_exhaustion(self):
        keys = ["u1", "u2", "u3", "u4", "u5"]
        core = {"u1", "a1"}
        self.assertEqual(
            fill(keys, core, range(5), [0, 1, 4, 4]), ["u2", "u5", "u3", "u4"]
        )
        self.assertEqual(fill(keys, core, range(5), [], 2), ["u2", "u3"])
        self.assertEqual(fill(keys, set(keys), range(5), []), [])
        self.assertEqual(list(nearby([0, 1, 2, 3], 4)), [0, 1, 2, 3])

    def test_session_cutoff(self):
        x = np.array([0.0, 0.0, 1.0, 0.0])
        present = np.array([0, 0, 1, 0], dtype=bool)
        y = anchored(x, present, np.array([0, 0, 1, 1]))
        self.assertEqual(y[0], y[1])
        self.assertGreater(y[3], y[1])

    def test_projection(self):
        from projection import project

        graph = {
            "episodes": [["u1", "u2"], ["u3", "u4"]],
            "dates": ["2024-04-01", "2024-04-02"],
            "claims": [["u4"], ["u1", "u2"]],
        }
        result = project(graph, {"u4", "u1", "u3"})
        self.assertEqual(result["mentions"], [(0, "u1"), (1, "u3"), (1, "u4")])
        self.assertEqual(result["no_eligible_day"], ["u3"])
        self.assertEqual(
            result["day_claims"], [["2024-04-01", ["u4"]], ["2024-04-02", ["u1"]]]
        )
        self.assertIsNone(result["value"])
