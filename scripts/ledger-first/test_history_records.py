import unittest
from itertools import product

from assertion_ledger import collect
from fields_ingest import import_scope
from history_cascade import classify, example
from history_ratings import parse_rating
from history_records import Timeline, choose, named
from history_trial import attach, match
from neighbor_trial import proof


class History(unittest.TestCase):
    def test_time(self):
        t = Timeline("a")
        t.report(1, "I rated my sleep as fair on March 2, 2024.")
        t.report(2, "I rated my sleep as good on March 7, 2024.")
        t.report(
            301,
            "Correction: I rated my sleep as poor on March 2, 2024, not fair because I checked.",
        )
        k, later = list(t.ledger)
        key = t.ledger[k]["key"]
        d = t.ledger[k]["day"]
        self.assertEqual(t.state(key, d, 300), "fair")
        self.assertEqual(t.state(key, d, 301), "poor")
        self.assertEqual(t.state(key, d + 5, 301), "good")
        self.assertIsNone(t.state(key, d, 0))
        self.assertEqual(t.read(k, 301)["changes"][0]["reason"], "I checked")
        self.assertEqual(t.read(later, 301)["changes"], [])
        self.assertEqual(len(t.evidence(k, 301)), 2)
        self.assertEqual(t.evidence(k, 0), [])
        with self.assertRaises(ValueError):
            t.report(2, "out of order")

    def test_grid(self):
        key = {
            "scope": "one",
            "actor": "we",
            "owner": "our",
            "action": "set",
            "subject": "mode",
        }
        record = {
            "key": key,
            "day": 42,
            "id": "old",
            "head": {"tick": 1, "value": "quiet"},
        }
        cases = []
        for flags in product([True, False], repeat=9):
            _scope, _actor, _owner, _action, _subject, day, unique, old, time = flags
            k = {
                f: v if ok else "other"
                for (f, v), ok in zip(key.items(), flags[:5], strict=True)
            }
            q = {
                "key": k,
                "day": 42 if day else 0,
                "tick": 2 if time else 1,
                "old": "quiet" if old else "bad",
                "fresh": "loud",
            }
            rows = (
                [record]
                if unique
                else [
                    record,
                    record | {"id": "second", "head": {"tick": 1, "value": "loud"}},
                ]
            )
            self.assertEqual(choose(q, rows), "old" if all(flags) else None)
            cases.append({"request": q, "records": rows})
        self.assertEqual(proof("HistoryGate", cases), ["old"] + [None] * 511)

    def test_changed_endpoint(self):
        raw = {
            1: "I rated my sleep as fair on March 2, 2024.",
            3: "I finished writing on March 6, 2024.",
            7: "Correction: I rated my sleep as poor on March 2, 2024, not fair.",
        }
        t = Timeline("test")
        for turn, text in raw.items():
            t.report(turn, text)
        idx = collect("test", raw, list(import_scope("test", raw.items())))[0]
        view = attach(idx, t)
        for label, want in [("poor", 4), ("fair", None)]:
            refs = [f"when i rated my sleep as {label}", "when i finished writing"]
            case, picks = match("test", refs, [[1], [3]], view)
            from assertion_walk import evaluate

            self.assertEqual(evaluate(case), want)
            self.assertEqual(picks[0][1]["support"][0][0], 7)

    def test_scale(self):
        s = "I rated my focus {} on May 3, 2024."
        for value in ("6/10", "7.5/10", "40%"):
            self.assertEqual(parse_rating("x", s.format(value))[2], value)
        for bad in ("0/0", "-1/10", "11/10", "130%", "about 6/10", "6/10 or 7/10", "5"):
            self.assertIsNone(parse_rating("x", s.format(bad)), bad)
        self.assertEqual(parse_rating("x", "I rated my focus 4/5 on March 1.")[1], 0)
        self.assertIsNone(
            named("x", "I planned to set my schedule to free on March 1, 2024")
        )

    def test_mixed_cycle(self):
        edges = [
            {"src": x, "dst": y, "hard": h}
            for x, y, h in [(0, 1, False), (1, 2, True), (2, 1, True), (0, 2, True)]
        ]
        graph = {"nodes": [0, 1, 2, 3], "seeds": [0], "cap": 3, "edges": edges}
        self.assertEqual(classify(graph), [2, 2, 2, 0])
        self.assertIsNone(classify(graph | {"cap": 2}))
        self.assertIsNone(classify(graph | {"nodes": [0, 1]}))
        self.assertEqual(classify(graph | {"seeds": []}), [0] * 4)
        self.assertEqual(classify(graph | {"edges": edges[:-1]}), [2, 1, 1, 0])
        self.assertEqual([r["blocked"] for r in example()[1]], [2, 0, 2])
