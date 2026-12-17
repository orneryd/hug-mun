"""Synthetic source-order links, packing invariants and paired analysis."""

import unittest

from chain_cross import cross_groups
from chain_ingest import build, topic
from chain_reach import distances
from chain_read import HEADER, candidates, fit, render
from chain_results import contrast


def observation(turn, start, text, target):
    return {
        "src": turn,
        "start": start,
        "stop": start + len(text),
        "key": str((turn, start)),
        "detail": text,
        "actor": "A",
        "action": "says",
        "target": target,
        "mode": "report",
    }


def fixture():
    texts = {1: "snow bike red", 2: "bike", 3: "blue", 4: "bike"}
    rows = [
        observation(1, 0, "snow", "it"),
        observation(1, 5, "bike", "BIKE."),
        observation(1, 10, "red", "red"),
        observation(2, 0, "bike", "bike"),
        observation(3, 0, "blue", "blue"),
        observation(4, 0, "bike", "bike"),
    ]
    return texts, rows


class TestChain(unittest.TestCase):
    def test_scoped(self):
        self.assertEqual(topic(" This   one!"), "this one")
        self.assertEqual(topic("It!"), "")
        self.assertEqual(topic("雪 "), "雪")
        data, paths, counts = build("A", *fixture())
        self.assertEqual(data["scope"], "A")
        self.assertEqual(counts["NEXT"], 2)
        self.assertEqual(counts["NEXT_MENTION"], 2)
        self.assertEqual(counts["NEXT_REPORT"], 3)
        self.assertEqual(paths["e2.0"]["Earlier"], "e1.5")
        self.assertEqual(paths["e2.0"]["Later"], "e4.0")
        self.assertEqual(paths["e1.10"]["Next"], "")
        _, other, _ = build("B", {2: "bike"}, [observation(2, 0, "bike", "bike")])
        self.assertEqual(other["e2.0"]["Earlier"], "")

    def test_order(self):
        _, paths, _ = build("A", *fixture())
        groups = candidates(paths, [(1, 5), (1, 5)], "red")
        self.assertEqual(groups, (["e1.5"], ["e1.10", "e1.0"], ["e2.0"]))
        self.assertEqual(cross_groups(paths, groups), (["e1.5"], ["e2.0"]))
        self.assertEqual(
            render(paths, ["e1.10", "e1.0"]), HEADER + "[Turn 1] snow … red"
        )
        body, keys, sizes, n = fit(paths, groups, len, 1000)
        self.assertEqual(body, HEADER + "[Turn 1] snow bike red\n[Turn 2] bike")
        self.assertEqual(sizes, [1, 2, 1])
        self.assertEqual(n, len(body))
        self.assertNotIn("e4.0", keys)
        measure = lambda s: 2 * len(s) + 1
        cap = measure(render(paths, keys[:2])) - 1
        body, keys, sizes, n = fit(paths, groups, measure, cap)
        self.assertEqual(keys, ["e1.5"])
        self.assertEqual(sizes, [1, 0, 0])
        self.assertLessEqual(n, cap)
        with self.assertRaises(ValueError):
            fit(paths, groups, measure, 0)

    def test_same_report_no_skip(self):
        texts, rows = fixture()
        rows[2]["target"] = "bike"
        _, paths, _ = build("A", texts, rows)
        groups = candidates(paths, [(1, 5)], "red")
        self.assertEqual(groups[2], [])
        self.assertEqual(cross_groups(paths, groups)[1], [])

    def test_depth(self):
        links = {
            "a": [None, "b"],
            "b": ["a", "c"],
            "c": ["b", "d"],
            "d": ["c", None],
            "x": [None, None],
        }
        self.assertEqual(distances(links, ["a", "d"]), {"a": 0, "b": 1, "c": 1, "d": 0})
        self.assertEqual(distances(links, ["a"]), {"a": 0, "b": 1, "c": 2, "d": 3})

    def test_overlap(self):
        texts, rows = fixture()
        for bad in [
            list(reversed(rows)),
            rows + rows[-1:],
            [rows[0], observation(1, 3, "w", "w")],
            [observation(9, 0, "x", "x")],
        ]:
            with self.assertRaises(ValueError):
                build("A", texts, bad)

    def test_paired(self):
        def grade(val):
            return {"credit": val, "judge_stop": "stop"}

        pairs = {
            f"A-01-{i}": {"chain": grade(c), "seeds": grade(s)}
            for i, (c, s) in enumerate([(0.5, 0), (1, 1), (0, 1), (None, 0)])
        }
        result = contrast(pairs, "chain", "seeds")
        self.assertEqual(
            [result[k] for k in ("n", "wins", "ties", "losses", "delta")],
            [3, 1, 1, 1, -0.5],
        )
