"""Frozen offline checks. No language model or transcript required."""

import csv
import unittest
from itertools import combinations

from diagnose import possible
from evaluate_ledger import STUDY, expand


def read(name):
    with (STUDY / name).open() as stream:
        return list(csv.DictReader(stream))


class LedgerTest(unittest.TestCase):
    def test_history(self):
        messages = [[0, 1], [0, 1], [2, 1], [0, 2], [0, 3]]
        self.assertEqual(expand([3], messages, "changes"), [3, 0, 4])
        self.assertEqual(expand([3], messages, "reports"), [3, 0, 1, 4])
        self.assertEqual(expand([3], messages, "adjacent"), [3, 2, 4])
        with self.assertRaises(ValueError):
            expand([0], [[1, 1]], "reports")

    def test_ceiling(self):
        self.assertTrue(possible([{1, 2}, {2, 3}], 1))
        self.assertFalse(possible([{1}, {2}, {3, 4}], 2))
        self.assertTrue(possible([{1}, {2}, {3, 4}], 3))
        self.assertFalse(possible([set()], 1))
        self.assertFalse(possible([{1}], 0))

    def test_parity(self):
        rows = read("routes.csv")
        self.assertEqual(len(rows), 73)
        expected = {(s, i) for s in ("500K", "1M") for i in range(1, 36)}
        control = {(r["split"], int(r["conversation"])): r for r in rows if r["route"] == "control"}
        self.assertEqual(set(control), expected)
        self.assertEqual(sum(int(r["identical_events"]) for r in control.values()), 162059)
        for r in rows:
            self.assertEqual(int(r["denied"]), {"control": 4, "live": 0, "auth": 3}[r["route"]])
            for k, v in r.items():
                if k.startswith("identical"):
                    self.assertGreater(int(v), 0)
                    self.assertEqual(v, control[r["split"], int(r["conversation"])][k])
        for r in read("ties.csv"):
            self.assertEqual(r["in_plugin"], r["qwen"])

    def test_alignment(self):
        rows = read("reader.csv")
        self.assertEqual(len(rows), 12)
        for r in rows:
            seq = list(map(int, r["provisional_matches_in_output_order"].split()))
            n = int(r["reference_count"])
            self.assertTrue(all(1 <= i <= n for i in seq))
            self.assertEqual(len(seq), len(set(seq)))
            self.assertEqual(int(r["missing"]), n - len(seq))
            self.assertEqual(int(r["inverted_pairs"]), sum(a > b for a, b in combinations(seq, 2)))
            self.assertEqual(int(r["exact"]), int(seq == list(range(1, n + 1))))

    def test_baseline(self):
        with (STUDY.parent / "feedback/by-question.csv").open() as f:
            old = {
                (r["split"], r["mode"], r["q"]): (r["packed_hits"], r["packed"])
                for r in csv.DictReader(f)
                if (r["model"], r["donor"], r["depth"]) == ("m3", "mini", "35")
            }
        new = {
            (r["split"], r["mode"], r["q"]): (r["hits"], r["complete"])
            for r in read("by-question.csv")
            if r["method"] == "base"
        }
        self.assertEqual(len(new), 272)
        self.assertEqual(new, old)
