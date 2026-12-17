"""Small tests for strict input, chronology, and paired comparisons."""

import csv
import unittest

from chain import expand, paths
from evaluate import OUT, links
from ingest import SOURCE, compile_history, generate


class History(unittest.TestCase):
    def test_claims(self):
        slots, held = compile_history(SOURCE)
        self.assertEqual(len(slots), 4)
        self.assertEqual(
            [v[0] for v in held], ["r2-1", "r2-2", "r3-1", "r3-2", "r8-1", "r9-1", "r10-1"]
        )
        self.assertEqual(
            slots["a", "bike", "condition"][4], [("r5-1", 8, "fixed"), ("r7-1", 9, "being fixed")]
        )
        self.assertEqual(slots["a", "lamp", "condition"][1], [("r1-2", 1, "fixed")])
        self.assertEqual(slots["a", "bike", "usage"][1], [("r1-3", 1, "used")])
        self.assertEqual(generate()[0].count("RETURN c.value AS state"), 9)

    def test_invalid(self):
        for owner, day, known in [("a", 1, 0), ("?", 1, 1), ("a", 0, 2), ("a", True, 1)]:
            with self.assertRaises(ValueError):
                compile_history([(owner, day, known, "The bike is fixed.")])
        _, held = compile_history(
            [("a", 4, 7, "The bike was broken."), ("a", 4, 6, "Correction: the bike was fixed.")]
        )
        self.assertEqual(len(held), 1)

    def test_chain(self):
        route = paths({2: 0, 3: 2, 5: 3}, 6)
        self.assertEqual(expand([2], route, "ends"), [2, 0, 5])
        self.assertEqual(expand([2], route, "both"), [2, 0, 3, 5])
        for bad in ({0: 0}, {1: 0, 2: 0}, {1: 2}, {2: -1}):
            with self.assertRaises(ValueError):
                paths(bad, 3)
        with self.assertRaises(AssertionError):
            links([[1, None, 3], [2, 0, 3]], [[0, 0], [0, 0]])

    def test_controls(self):
        with (OUT.parent / "ledger/by-question.csv").open() as f:
            old = {
                (r["split"], r["q"], r["mode"], r["method"]): (r["hits"], r["complete"], r["chars"])
                for r in csv.DictReader(f)
                if r["method"] in ("base", "rrf")
            }
        with (OUT / "by-question.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 272 * 8)
        self.assertEqual(len(old), 544)
        for r in rows:
            self.assertLessEqual(int(r["chars"]), 20000)
            if r["method"] in ("base", "rrf"):
                self.assertEqual(
                    old[r["split"], r["q"], r["mode"], r["method"]],
                    (r["hits"], r["complete"], r["chars"]),
                )
