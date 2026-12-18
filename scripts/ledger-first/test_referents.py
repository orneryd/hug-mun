import unittest
from copy import deepcopy
from itertools import product

from assertion_ledger import collect
from assertion_walk import evaluate
from endpoint_refs import fragments
from fields_ingest import import_scope
from neighbor_trial import proof
from referent_controls import fixture
from referent_extra import STORY
from referent_ingest import abstract, answers, history, ingest
from referent_trial import bind, resolve


class Referents(unittest.TestCase):
    def test_version_history(self):
        registry, events = fixture(STORY)
        k = next(iter(registry))
        traces = [history(registry, events, k, t) for t in range(5)]
        self.assertEqual(
            [r["value"] for r in traces],
            [None, "colleague:kai", "colleague:omar", "colleague:kai", "colleague:kai"],
        )
        self.assertEqual([len(r["changes"]) for r in traces], [0, 0, 1, 2, 2])
        a, b, rejected = events
        self.assertEqual([a["CORRECTS"], b["CORRECTS"]], [k, k])
        self.assertEqual(a["SUPERSEDES"], k)
        self.assertEqual(b["SUPERSEDES"], a["id"])
        self.assertIsNone(rejected["CORRECTS"])
        self.assertIsNone(rejected["SUPERSEDES"])
        self.assertEqual(traces[2]["changes"][0]["reason"], "I checked the calendar")
        self.assertIsNone(traces[3]["changes"][-1]["reason"])
        self.assertEqual(traces[4]["changes"], traces[3]["changes"])
        self.assertEqual(history(registry, events[:1], k, 2), traces[2])
        for field in ("scope", "old", "SUPERSEDES", "new"):
            tamper = deepcopy(events)
            tamper[0][field] = "other"
            with self.assertRaises(ValueError):
                history(registry, tamper, k, 3)
        with self.assertRaises(ValueError):
            history(registry, events[1:], k, 3)

    def test_scope_and_stale_grid(self):
        cases = []
        for scope, typed, fresh, unique, monotone, old in product(
            (True, False), repeat=6
        ):
            edit = {
                "sameScope": scope,
                "typed": typed,
                "fresh": "b" if fresh else "a",
                "nTargets": 1 if unique else 2,
                "tick": 2 if monotone else 1,
                "old": "a" if old else "c",
            }
            case = {
                "tick": 1,
                "choice": {"targets": ["a"], "blocked": False},
                "edits": [edit],
                "reads": [0, 1, 2, 3],
            }
            new = "b" if all((scope, typed, fresh, unique, monotone, old)) else "a"
            self.assertEqual(answers(case), [None, "a", new, new])
            cases.append(case)
        self.assertEqual(proof("Referents", cases), [answers(c) for c in cases])

    def test_ambiguous_correction(self):
        registry, events = fixture(
            "My tutor is Mary. I met her at home on June 1. I called her on June 2.|Correction: I meant my tutor Sue, not my tutor Mary."
        )
        self.assertEqual(len(events[0]["candidates"]), 2)
        self.assertIsNone(events[0]["CORRECTS"])
        self.assertEqual(
            [history(registry, events, k, 2)["value"] for k in registry],
            ["tutor:mary", None],
        )

    def test_query_by_name_then_role(self):
        raw = {
            1: "I visited my mentor, Tessa. I met her at school on March 2, 2024.",
            3: "Correction: I meant my mentor Nina, not my mentor Tessa.",
            5: "I finished writing on March 6, 2024.",
        }
        index = collect("x", raw, list(import_scope("x", raw.items())))[0]
        ledger, events = ingest("x", raw, index)
        for latest, ok, no in [(False, "Tessa", "Nina"), (True, "Nina", "Tessa")]:
            view = bind(index, {"ledger": ledger, "events": events}, latest)
            for who, want in [
                (ok, 4),
                ("my mentor", 4),
                (no, None),
                ("my coach", None),
            ]:
                refs = fragments(
                    f"How many days between when I met {who} at school and when I finished writing?"
                )
                case, _ = resolve("x", refs, [[1], [5]], view)
                self.assertEqual(evaluate(case), want, who)

    def test_abstract_objects(self):
        self.assertEqual(
            abstract("We reviewed my sleep quality, ")[0], "sleep quality:"
        )
        for prefix in (
            "Did you review my score?",
            "What if my score, ",
            "I checked my score and my speed, ",
            "It was their score, ",
            "I compared my rank or score, ",
        ):
            self.assertIsNone(abstract(prefix), prefix)
