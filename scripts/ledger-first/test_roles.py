"""Differential checks for date roles, without inference or benchmark data."""

import itertools
import unittest
from collections import defaultdict
from pathlib import Path

from clock_graph import verify
from dual_graph import gate
from role_batch import numbered_payload, plan
from role_graph import ARMS, project, request
from role_infer import CODES, batches, evidence, payload_for, synthetic
from role_votes import key
from test_clocks import event


class RoleTests(unittest.TestCase):
    def test_witness(self):
        items = synthetic()
        self.assertTrue(all(r["bound"] for r in items))
        self.assertTrue(items[1]["onset"])
        self.assertTrue(items[2]["foreign"])
        self.assertTrue(items[3]["foreign"])
        self.assertFalse(items[3]["near"])
        self.assertFalse(items[9]["near"])
        clause = "I repaired it on March 6, 2024 and March 6, 2024."
        item = event(1, clause) | {"start": 0, "stop": len(clause), "local": True}
        self.assertFalse(evidence(clause, item)["bound"])
        with self.assertRaises(AssertionError):
            evidence("X" + clause, item)

    def test_requests(self):
        records = synthetic()
        for width in (1, 6):
            pieces = list(batches(records, width))
            self.assertEqual(list(itertools.chain.from_iterable(pieces)), records)
            for part in pieces:
                payload = payload_for({"model_alias": "test"}, part)
                self.assertEqual(payload["grammar"].count("["), width)
                self.assertFalse(payload["chat_template_kwargs"]["enable_thinking"])
                self.assertNotIn('"scope"', payload["messages"][1]["content"])

    def test_routing(self):
        r = event(1, "I fixed it on 2024-03-06.")
        calls = []
        for arm, label, bits in itertools.product(
            ARMS,
            [*CODES, "?"],
            itertools.product((False, True), repeat=5),
        ):
            bound, near, foreign, onset, correction = bits
            flags = {"bound": bound, "near": near, "foreign": foreign, "onset": onset}
            calls.append(
                request(
                    r | {"correction": correction}, flags, label, arm, defaultdict(list)
                )
            )
        with gate("roles") as run:
            results = run(calls)
        self.assertEqual(len(results), 1344)
        for q, (field, accepted) in zip(calls, results, strict=True):
            self.assertEqual(q["item"]["field"], field)
            self.assertEqual(accepted, bool(field) and not q["evidence"]["correction"])

    def test_positions(self):
        positions = defaultdict(list)
        for numbered, _, indices in plan():
            for i, k in enumerate(indices):
                positions[len(indices), numbered, k].append(i)
        self.assertEqual(len(positions), 60)
        for (width, _, _), items in positions.items():
            self.assertEqual(sorted(items), list(range(width)))
        p = numbered_payload({"model_alias": "test"}, synthetic()[:6])
        self.assertIn("numbered", p["messages"][0]["content"])
        self.assertEqual(p["grammar"].count("["), 6)

    def test_guard(self):
        cases = synthetic()
        for i, label, expected in [
            (0, "O", "occurrence"),
            (1, "S", "start"),
            (1, "O", ""),
            (2, "O", ""),
            (3, "O", ""),
            (9, "S", ""),
            (0, "C", ""),
            (4, "O", ""),
        ]:
            q = request(
                event(1, cases[i]["input"][0]),
                cases[i],
                label,
                "isolated",
                defaultdict(list),
            )
            self.assertEqual(q["item"]["field"], expected)
        for label in "DRU":
            q = request(
                event(1, cases[0]["input"][0]),
                cases[0],
                label,
                "single_typed",
                defaultdict(list),
            )
            self.assertEqual(q["item"]["field"], "")

    def test_correction(self):
        claims, why = fixture()
        self.assertEqual([x["turn"] for x in claims], [1, 2, 4, 5, 6])
        self.assertEqual(why["e3.0"], "role")
        self.assertEqual(why["e7.0"], "role")
        self.assertEqual(why["e8.0"], "clock")
        self.assertEqual(claims[2]["revises"], "e1.0")
        self.assertEqual(
            [x["field"] for x in claims],
            ["occurrence", "start", "occurrence", "occurrence", "start"],
        )


def fixture():
    rows = []
    labels = {}
    codes = {}
    for t, (text, label) in enumerate(
        [
            ("The bike was repaired on March 6, 2024.", "O"),
            ("I started to repair it on March 6, 2024.", "S"),
            ("The deadline was March 8, 2024.", "D"),
            ("Correction, the bike was still broken on March 6, 2024.", "C"),
            ("I repaired it on March 9, 2024.", "O"),
            ("I started again on March 7, 2024.", "S"),
            ("I repaired it on March 5, 2024.", "C"),
            ("Correction, I repaired it on March 4, 2024.", "C"),
        ],
        1,
    ):
        r = event(t, text) | {"start": 0, "stop": len(text), "local": True}
        codes[key(r)] = evidence(text, r)
        rows.append(r)
        labels[key(r)] = label
    with gate("roles") as apply:
        return project(rows, codes, labels, "checked", apply)


if __name__ == "__main__":
    import sys

    rows, _ = fixture()
    with gate("clocks") as run:
        arcs, _, reads = verify("control", rows, run, Path(sys.argv[1]))
    assert sorted(arcs) == [
        ["PRECEDES", "e1.0", "e5.0"],
        ["PRECEDES", "e2.0", "e6.0"],
        ["SUPERSEDES", "e4.0", "e1.0"],
    ]
    print(arcs, len(reads))
