import unittest

import numpy as np

from police import evaluate, rankings, retrospective, snapshots
from tracks import states


class TestRetrieval(unittest.TestCase):
    def test_query_removed_before_solving(self):
        # Query x would eliminate x from the earlier observation if left in.
        pool = {0: [("x", 1, 0), ("y", 1, 0)], 1: [("x", 1, 0)]}
        self.assertEqual(retrospective(pool, {(0, 1, 1, 1)}, 1), {0: {"x", "y"}})

    def test_earlier_snapshot_and_unbound_report(self):
        items = {i: {"received": i} for i in range(3)}
        a, b, uncertain = ({"a"},), ({"b"},), ({"a", "b"},)
        rounds = [
            ("arrival", 0, {0: uncertain}, {}),
            ("arrival", 1, {0: uncertain, 1: b}, {}),
            ("arrival", 2, {0: a, 1: b, 2: a}, {}),
        ]
        cursor = snapshots(items, rounds, {})
        views = [next(cursor) for _ in items]
        self.assertEqual(views[-1], ("arrival", 2, {0: {"a", "b"}, 1: {"b"}}))
        calls = []

        def watch(matrix, groups):
            calls.append(groups)
            return states(matrix, groups)

        ranked = rankings(items, views, np.eye(3, dtype=np.float32), watch)
        self.assertEqual(calls, [["*"], [None], ["*", "*"], [None, "b"]])
        self.assertEqual(ranked[-1]["ranked"], "1 2")

    def test_no_ties_or_future_receipts_in_pool(self):
        items = {i: {"received": t} for i, t in enumerate([1, 2, 2, 3])}
        views = [("final", 2, {0: {"a"}, 1: {"b"}, 3: {"a"}})]
        rows = rankings(items, views, np.eye(4, dtype=np.float32), states)
        self.assertEqual([r["ranked"] for r in rows], ["1"] * 3)
        result = evaluate(rows, {1: "a", 2: "b", 3: "b", 4: "a"})
        self.assertEqual([r["eligible"] for r in result], [0, 0, 0])

    def test_hits_are_not_complete_coverage(self):
        rows = [
            {
                "stage": "arrival",
                "arm": "raw",
                "position": i,
                "candidates": i - 1,
                "grouped": 0,
                "ranked": rank,
            }
            for i, rank in [(1, ""), (2, "1"), (5, "2 4 3 1")]
        ]
        (result,) = evaluate(rows, {1: "a", 2: "b", 3: "b", 4: "a", 5: "a"})
        self.assertEqual((result["eligible"], result["no_same_prior"]), (1, 2))
        self.assertEqual(
            (result["hit1"], result["hit3"], result["complete3"]), (0, 1, 0)
        )
        self.assertEqual((result["same_recovered3"], result["same_prior"]), (1, 2))
