import csv
import unittest
from collections import defaultdict
from pathlib import Path

import numpy as np

from align import associations, proposals, rotation, support, tokens
from exercise import CHANGE, TODAY, snapshot
from retrieve_hints import rerank
from stage import trim


class Tests(unittest.TestCase):
    def test_two(self):
        gs = [1, 1, 2, 3, 4]
        samples = list(zip(range(5), range(5), strict=True))
        short = trim(samples, gs)
        self.assertEqual(short, [[0, 0], [2, 2], [3, 3]])
        for i in range(5):
            self.assertEqual(support(samples, gs, i), support(short, gs, i))
        self.assertFalse(support(samples[:3], gs, 2))
        self.assertFalse(support(samples[:3], gs, 0))
        self.assertEqual(rotation(gs), [1, 0, 2, 3, 4])

    def test_paired(self):
        u = [{"bike"}] * 2 + [set() for _ in range(8)]
        a = [{"bicycle", "bike"}] * 2 + [set() for _ in range(8)]
        gs = list(range(10))
        links = associations(u, a, gs, gs)
        self.assertEqual(links, {"bicycle": [["bike", 1, [(0, 0), (1, 1)]]]})
        self.assertFalse(associations(u, a, [0, 0, *gs[2:]], gs))
        self.assertFalse(list(proposals(links, gs, 0, {"bicycle"}, {"bike"})))
        self.assertFalse(list(proposals(links, gs, 2, {"bicycle", "bike"}, {"bike"})))
        self.assertFalse(
            list(proposals(links, gs, 2, {"bicycle"}, {"bike", "bicycle"}))
        )
        self.assertEqual(len(list(proposals(links, gs, 2, {"bicycle"}, {"bike"}))), 1)

    def test_preserve(self):
        g = list(range(100))
        docs = [set() for _ in g]
        docs[-1] = {"wheel"}
        links = {"bike": [["wheel", 1.0, [(0, 0), (1, 1)]]]}
        top, hints = rerank(
            np.arange(100), {"bike"}, docs, defaultdict(list, wheel=[99]), g, links
        )
        self.assertEqual(list(top[:24]), g[:24])
        self.assertEqual(sorted(top), g)
        self.assertIn(99, top[:96])
        self.assertEqual(set(hints), {99})

    def test_correction(self):
        early, late = [snapshot(d) for d in ("2033-06-09", TODAY)]
        self.assertFalse(any(x["Kind"] == "CORRECTS" for x in early["Edges"]))
        self.assertEqual(
            [(x["From"], x["To"]) for x in late["Edges"] if x["Kind"] == "CORRECTS"],
            [("c6", "c1")],
        )
        self.assertEqual(
            next(x["Props"]["until"] for x in late["Nodes"] if x["ID"] == "c1"), CHANGE
        )
        self.assertEqual(early, snapshot("2033-06-09"))

    def test_fiction(self):
        file = (
            Path(__file__).resolve().parents[2]
            / "notes/ai-generated/temporal-agreement/reports.csv"
        )
        with file.open() as f:
            docs = [tokens(row["text"]) for row in csv.DictReader(f)]
        self.assertEqual(len(docs), 20)
        g = list(range(20))
        self.assertEqual(associations(docs, [set() for _ in docs], g, g), {})


class Boundaries(unittest.TestCase):
    def test_containment(self):
        from spans import prefer

        hits = [["a b", "x"], ["b", "x"], ["b", "y"]]
        self.assertEqual(prefer(hits, {"a b": [(0, 3)], "b": [(2, 3)]}), [["a b", "x"]])
        self.assertEqual(len(hits), 3)
        for other in [
            hits + [["a b", "y"]],
            hits[1:],
            hits[::2],
            hits + [["b c", "x"]],
            hits + [["z", "x"]],
        ]:
            self.assertEqual(
                prefer(
                    other,
                    {"a b": [(0, 3)], "b": [(2, 3)], "b c": [(2, 5)], "z": [(6, 7)]},
                ),
                other,
            )
        self.assertEqual(prefer(hits, {"a b": [(0, 3)], "b": [(2, 3), (4, 5)]}), hits)
