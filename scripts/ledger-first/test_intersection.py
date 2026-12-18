"""Counterexamples to inferring truth from agreement or repeated retrieval."""

import unittest
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from dual_graph import gate
from intersection_loop import (
    Corpus,
    Hit,
    adjacency,
    feedback,
    fusion,
    iterate,
    loops,
    reconcile,
    report_trail,
)


def controls():
    # A work order and an independent inspection identify the same repair.
    t = {
        "scope": "workshop",
        "event": "job-1",
        "subject": "bike-1",
        "claim": "replacement restored motion",
        "source": "invoice",
        "origin": "repairer",
        "reported": 3,
        "replaced": None,
        "attested": True,
    }
    c = t | {"source": "inspection", "origin": "inspector", "reported": 5}
    baseline = {
        "temporal": t,
        "causal": c,
        "known": 5,
        "causeAt": 10,
        "effectAt": 11,
        "attributed": True,
        "independent": True,
        "surveyed": True,
        "conflicts": [],
        "rounds": 1,
        "accesses": 0,
    }
    yield "supported", baseline, [True, True]
    for name, patch in [
        ("later_report", {"known": 4}),
        ("reversed", {"causeAt": 12}),
        ("simultaneous", {"causeAt": 11}),
        ("unknown_time", {"effectAt": None}),
        ("only_outcome", {"attributed": False}),
        ("shared_witness", {"independent": False}),
        ("unchecked", {"surveyed": False}),
        ("live_dispute", {"conflicts": [t | {"claim": "no effect", "reported": 5}]}),
    ]:
        yield name, baseline | patch, [True, False]
    for key, val in [
        ("subject", "bike-2"),
        ("claim", "still broken"),
        ("source", "invoice"),
        ("origin", "repairer"),
        ("origin", ""),
        ("replaced", 5),
        ("attested", False),
        ("event", "job-2"),
        ("scope", "elsewhere"),
    ]:
        yield (
            "different_" + key + "_" + str(val),
            baseline | {"causal": c | {key: val}},
            [key not in ("event", "scope"), False],
        )
    yield (
        "retired_dispute",
        baseline | {"conflicts": [t | {"claim": "no effect", "replaced": 5}]},
        [True, True],
    )
    yield (
        "future_dispute",
        baseline | {"conflicts": [t | {"claim": "no effect", "reported": 6}]},
        [True, True],
    )


class IntersectionTest(unittest.TestCase):
    def test_admission(self):
        items = list(controls())
        with gate("intersection") as check:
            for rounds in (1, 100):
                actual = check(
                    [
                        r | {"rounds": rounds, "accesses": 500 * rounds}
                        for _, r, _ in items
                    ]
                )
                for (name, _, expected), value in zip(items, actual, strict=True):
                    self.assertEqual(value, expected, name)

    def test_same_text_is_not_confirmation(self):
        a = Hit(0, "e1.2", True, True)
        b = Hit(0, "e1.3", True, True)
        with gate("intersection") as check:
            self.assertEqual(reconcile("bike", ((a,), (a,)), 4, check), ({0}, set()))
            self.assertEqual(reconcile("bike", ((a,), (b,)), 4, check), (set(), set()))
            self.assertEqual(reconcile("bike", ((a,), ()), 4, check), (set(), set()))

    def test_stopping(self):
        self.assertEqual(iterate(lambda x: x, 1), ([1, 1], "stable"))
        self.assertEqual(iterate(lambda x: 1 - x, 0), ([0, 1, 0], "cycle"))
        self.assertEqual(iterate(lambda x: x + 1, 0), ([0, 1, 2, 3], "limit"))

    def test_priority(self):
        a, b = Hit(0, "e1.0", True, False), Hit(1, "e2.0", True, False)
        state = ((a, b), (a, b))
        self.assertEqual(fusion(state, [0, 1, 2], {1}), [1, 0, 2])
        self.assertEqual(fusion(state, [0, 1, 2], {1}, {0}), [0, 1, 2])

    def test_two_hops(self):
        # Only a second query can follow the second link.
        positions = [f"e{k}.0" for k in range(1, 28)]
        paths = {x: {"Turn": i, "Quote": "text"} for i, x in enumerate(positions, 1)}
        index = {i: [x] for i, x in enumerate(positions, 1)}
        records = Corpus(list(index), paths, index)
        row = {
            "Hybrid": ["bike"],
            "paths": {"bike": {"report": ["e1.0", "e26.0", "e27.0"]}},
        }
        seeds, links = report_trail(row)
        graphs = [adjacency(links), adjacency([])]
        base = np.array([0.5] * 25 + [0.49, 0.48])
        with ThreadPoolExecutor(2) as pool:
            _, _, joint, status = loops(
                pool,
                records,
                graphs,
                seeds,
                base,
                "bike",
                ["before after", "cause effect"],
            )
        self.assertEqual(status, "stable")
        self.assertNotIn(26, {h.row for h in joint[0][0]})
        self.assertIn(26, {h.row for h in joint[-1][0]})
        self.assertNotIn(26, {h.row for h in joint[-1][1]})

    def test_shared_words(self):
        paths = {
            f"e{i}.0": {"Turn": i, "Quote": text}
            for i, text in enumerate(
                [
                    "axle frame spoke pedal",
                    "brake",
                    "axle frame spoke pedal brake",
                    "rack",
                    "bell",
                    "bag",
                ],
                1,
            )
        }
        corpus = Corpus(list(range(1, 7)), paths, {})
        hits = (Hit(0, "e1.0", True, False), Hit(1, "e2.0", True, False))
        self.assertNotIn("spoke", feedback(corpus, hits, set(), set()))
        self.assertIn("spoke", feedback(corpus, hits, {0}, set()))


if __name__ == "__main__":
    unittest.main()
