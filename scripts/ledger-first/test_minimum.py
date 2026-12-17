"""Independent regression checks against the executable minimum evidence policy."""

import itertools
import unittest

from minimum_controls import BIKES, BLUE, KEY, MTB, RED
from minimum_evidence import field, item, mention, resolver, trial
from minimum_matrix import shortest


class TestMinimum(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service = resolver()
        cls.run_policy = staticmethod(cls.service.__enter__())
        cls.addClassCleanup(cls.service.__exit__, None, None, None)

    def test_empty_inventory(self):
        rows = [
            mention([], facts, complete=c)
            for c in (True, False)
            for facts in ([], [KEY])
        ]
        self.assertEqual(
            self.run_policy(rows)["mentions"], [{"key": None, "minimum": None}] * 4
        )

    def test_invariance(self):
        rows = [
            mention(inv, fs, complete=True)
            for inv in itertools.permutations(BIKES)
            for fs in itertools.permutations([RED, MTB, MTB])
        ]
        self.assertEqual(
            self.run_policy(rows)["mentions"], [{"key": "A", "minimum": 2}] * len(rows)
        )

    def test_do_not_drop_conflicts_for_a_shorter_proof(self):
        rows = [mention(BIKES, [KEY, BLUE]), mention(BIKES, [KEY, field("id", "B")])]
        self.assertEqual(
            self.run_policy(rows)["mentions"], [{"key": None, "minimum": None}] * 2
        )

    def test_minimum_is_not_a_count_threshold(self):
        cases = [
            (BIKES[:1], [], 0),
            (BIKES[:2], [MTB, RED], 1),
            (BIKES, [MTB, RED], 2),
            (BIKES, [RED] * 6, None),
        ]
        results = self.run_policy(
            [mention(inv, fs, complete=True) for inv, fs, _ in cases]
        )
        self.assertEqual(
            [m["minimum"] for m in results["mentions"]], [z for _, _, z in cases]
        )
        self.assertEqual(
            shortest([0, 1, 2], (0, 0, 0), list(itertools.product(range(2), repeat=3))),
            3,
        )

    def test_shared_candidate_is_insufficient(self):
        a = mention(BIKES, [RED], complete=True)
        b = mention(BIKES, [MTB], complete=True, source="e2.0")
        out = self.run_policy(
            trials=[trial(a, b)],
            relations=[[(1, 1), (2, 2)], [(1, 1), (2, 1)], [(1, 2)], []],
        )
        self.assertEqual(out["trials"], [{"history": [], "verdict": "candidate"}])
        self.assertEqual(out["relations"], [True, None, False, None])

    def test_reused_tag_and_context(self):
        tag = field("tag", "13")
        both = [item("X", [tag], untilDay=5), item("Y", [tag], since=5)]
        old = mention(both, [tag], day=4, complete=True)
        current = mention(both, [tag], day=5, complete=True, source="e2.0")
        other = mention(
            [item("X", scope="other")], [field("id", "X")], scope="other", source="e2.0"
        )
        out = self.run_policy(
            [old, current, other], [trial(old, current), trial(old, other)]
        )
        self.assertEqual([m["key"] for m in out["mentions"]], ["X", "Y", "X"])
        self.assertEqual([r["verdict"] for r in out["trials"]], ["reject", "reject"])

    def test_open_world_requires_external_support(self):
        self.assertEqual(
            self.run_policy([mention(BIKES, [RED, MTB]), mention(BIKES, [KEY])])[
                "mentions"
            ],
            [{"key": None, "minimum": None}, {"key": "A", "minimum": 1}],
        )
