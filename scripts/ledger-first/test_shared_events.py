"""Controlled replay tests. These examples are synthetic."""

import unittest

from chain_read import render
from dual_graph import gate
from intersection_loop import Corpus, Hit, provisional, reconcile, summarize
from shared_ingest import assemble, proposal
from shared_replay import Study, adjacent, attach, extend


def event(turn, offset, subject="red"):
    return {
        "scope": "shop",
        "source": f"e{turn}.{offset}",
        "recorded": turn,
        "offset": offset,
        "subject": subject,
        "occurrence": "happened",
        "numeric": False,
        "facets": [],
    }


class SharedTest(unittest.TestCase):
    def test_lean_admission(self):
        base = proposal(event(1, 0), event(1, 5), "RESULTED_IN", False, True)
        bad = [
            {"other": "home"},
            {"source": ""},
            {"target": "e1.0"},
            {"reported": 2},
            {"participant": "blue"},
            {"kind": "PRECEDES"},
            {"kind": "CO_MORBID"},
            {"happened": False},
            {"denied": True},
            {"apart": True},
            {"uniqueOwner": False},
        ]
        with gate("shared") as apply:
            self.assertEqual(
                apply(
                    [base, base | {"kind": "CAUSED", "participant": ""}]
                    + [base | x for x in bad]
                ),
                [True, True] + [False] * len(bad),
            )

    def test_failed_repair_keeps_individual_reports(self):
        earlier, repair, failed, other = (
            event(1, 0),
            event(3, 0),
            event(3, 10, ""),
            event(2, 0, "blue"),
        )
        failed.update(outcome="failure", impact="unchanged")
        records = {a["source"]: a for a in [repair, failed, other, earlier]}
        with gate("shared") as apply:
            obj = assemble(records, [("e3.0", "e3.10", "RESULTED_IN", False)], apply)
        self.assertEqual(obj["reports"], [("e1.0", "e3.0")])
        self.assertEqual(obj["owner"], {"e3.10": "e3.0"})
        self.assertEqual(repair["facets"], [["RESULTED_IN", "e3.10"]])
        self.assertEqual(records["e3.10"]["impact"], "unchanged")
        self.assertEqual(len(records), 4)
        state = ((Hit(2, "e3.0", True, True),), (Hit(2, "e3.10", True, True),))
        mapped = attach(state, obj["owner"])
        request = provisional("shop", state[0][0], state[1][0], 2, obj["owner"])
        self.assertEqual(request["causal"]["event"], "e3.0")
        self.assertEqual(request["causal"]["source"], "e3.10")
        self.assertEqual(summarize(state)["joint_hops"], 0)
        self.assertEqual(summarize(mapped)["joint_hops"], 1)
        with gate("intersection") as apply:
            self.assertEqual(
                reconcile("shop", state, 2, apply, obj["owner"]), ({2}, set())
            )

    def test_no_transitive_or_ambiguous_alias(self):
        for edges, want in [
            ([(0, 1), (1, 2)], {"e1.2": "e1.1"}),
            ([(0, 2), (1, 2)], {}),
            ([(0, 1), (1, 0)], {}),
        ]:
            records = {f"e1.{i}": event(1, i) for i in range(3)}
            with gate("shared") as apply:
                obj = assemble(
                    records,
                    [(f"e1.{x}", f"e1.{y}", "CAUSED", False) for x, y in edges],
                    apply,
                )
            self.assertEqual(obj["owner"], want)

    def test_budget_skips_oversize_without_losing_evidence(self):
        paths = {
            i: {
                "Turn": 1,
                "Offset": i,
                "ID": i,
                "Next": i + 1,
                "Quote": "x" * (200 if i == 1 else 5),
            }
            for i in range(30)
        }
        self.assertEqual(adjacent({1: [0, 1], 3: [2, 3]})[1], {0})
        self.assertEqual(
            extend(paths, [0], [0, 1, 2, 3], len(render(paths, [0, 2]))), [0, 2]
        )
        self.assertEqual(extend(paths, [0], [1, 2], len(render(paths, [0]))), [0])
        self.assertEqual(extend(paths, [0], range(30), 16000), list(range(25)))

    def test_capture_belongs_to_question_at_selection_time(self):
        paths = {
            k: {"Turn": 1, "ID": k, "Offset": j, "Quote": "red bicycle", "Next": ""}
            for j, k in enumerate(("e1.0", "e1.5"))
        }
        study = Study.__new__(Study)
        study.diagnostics = []
        study.scope = "shop"
        study.corpus = Corpus([1], paths, {1: list(paths)})
        study.near = adjacent(study.corpus.index)
        study.related = {}
        study.numeric = set()
        for i, k in enumerate(paths):
            packets = {"A": [k]}
            tight = {}
            study.expand(i, "Which bike?", packets, tight, len(render(paths, [k])))
            self.assertEqual(tight["G"], [k])
            self.assertEqual(set(packets["N"]), set(paths))
        self.assertEqual(
            [(s, i, d["A"], d["G"]) for s, i, d in study.diagnostics],
            [("shop", 0, ["e1.0"], ["e1.5"]), ("shop", 1, ["e1.5"], ["e1.0"])],
        )
