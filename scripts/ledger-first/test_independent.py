import unittest
from itertools import product

from endpoint_refs import fragments
from fields_ingest import import_scope
from independent_gate import accepts, evaluate, follow, ledger, preserved, resolve
from independent_search import fuse, lexical, terms, top
from independent_trial import pack
from neighbor_trial import proof
from temporal_packets import INTRO

Q = "How many days between when I mailed the blue parcel and when I received my repair invoice?"
RAW = {
    1: "I received my repair invoice on March 3, 2024.",
    3: "I fixed my orange bicycle on March 1, 2024.",
    5: "I mailed the blue parcel on February 28, 2024.",
}


def trial(raw, question=Q, strict=True):
    index, successors = ledger("lab", raw, import_scope("lab", raw.items()), strict)
    sides = fragments(question)
    assert sides
    scores = lexical(raw.values(), [terms(q) for q in sides])
    ranks = [top(list(raw), s, True) for s in scores]
    items = [
        resolve("lab", q, turns, index, strict)
        for q, turns in zip(sides, ranks, strict=True)
    ]
    (a, _), (b, _) = items
    return ranks, items, follow(a, b, successors)


class Independent(unittest.TestCase):
    def test_walk(self):
        ranks, items, path = trial(RAW)
        (a, _), (b, _) = items
        self.assertEqual((a["turn"], b["turn"]), (5, 1))
        self.assertEqual([e["dst"] - e["src"] for e in path], [2, 2])
        expected = [True, True, True, 4]
        self.assertEqual(evaluate(a, b, path), expected)
        base = {"ids": [3], "evidence": INTRO + "[Turn 3] " + RAW[3] + "\n"}
        plain, chain = pack(base, RAW, ranks, items, 4)
        self.assertNotIn("Elapsed", plain["evidence"])
        self.assertIn("Elapsed A to B: 4 days", chain["evidence"])
        for packet in (plain, chain):
            self.assertEqual(packet["ids"], [1, 3, 5])
            self.assertTrue(all(text in packet["evidence"] for text in RAW.values()))
        self.assertEqual(
            proof("Endpoints", [{"a": a, "b": b, "path": path}]), [expected]
        )

    def test_gap(self):
        _, items, path = trial(RAW)
        (a, _), (b, _) = items
        self.assertTrue(accepts(a) and accepts(b))
        for bad in (
            [],
            path[1:],
            path[:1],
            list(reversed(path)),
            [path[0] | {"scope": "other"}, path[1]],
            [path[0], path[1] | {"dst": a["ordinal"]}],
        ):
            self.assertEqual(evaluate(a, b, bad)[2:], [False, None])
        self.assertEqual(follow(a, b, {}), [])
        self.assertEqual(follow(b, a, {b["ordinal"]: a["ordinal"]}), [])

    def test_deadline(self):
        q = "How many days between when I mailed the blue parcel and the repair invoice deadline?"
        _, items, path = trial(
            RAW | {1: "The repair invoice deadline is March 3, 2024."}, q
        )
        (a, _), (b, _) = items
        self.assertTrue(accepts(a) and accepts(b))
        self.assertFalse(b["occurred"])
        self.assertFalse(path)

    def test_no_inferred_year(self):
        _, items, path = trial(RAW | {5: "I mailed the blue parcel on February 28."})
        (a, _), (b, _) = items
        self.assertTrue(accepts(a) and accepts(b))
        self.assertEqual(a["ordinal"], 0)
        self.assertFalse(path)

    def test_independent_rival(self):
        _, first, _ = trial(RAW)
        _, items, path = trial(
            RAW | {7: "I mailed the blue parcel on February 29, 2024."}
        )
        self.assertFalse(path)
        self.assertTrue(items[0][0]["ambiguous"])
        self.assertFalse(accepts(items[0][0]))
        self.assertEqual(items[1], first[1])

    def test_amount(self):
        query = "i had saved $1,200 by early June"
        msg = "I've saved $3,200 towards my car fund by December 1"
        for strict, expected in ((False, True), (True, False)):
            index, _ = ledger("x", {1: msg}, import_scope("x", [(1, msg)]), strict)
            a, _ = resolve("x", query, [1], index, strict)
            self.assertEqual(accepts(a), expected)
        self.assertTrue(preserved("I spent $1,200", "I spent $1200 on food"))
        self.assertFalse(preserved("7 hours", "7 days"))
        self.assertFalse(preserved("August 10", "June 10"))
        self.assertFalse(preserved("£30", "$30"))

    def test_grid(self):
        _, items, path = trial(RAW)
        (a, _), (b, _) = items
        cases = []
        results = []
        for left, right, same, planned, broken in product((False, True), repeat=5):
            x = a | {"identity": left}
            y = b | {
                "ambiguous": not right,
                "turn": x["turn"] if same else b["turn"],
                "occurred": not planned,
            }
            edges = path[1:] if broken else path
            valid = left and right and not (same or planned or broken)
            result = evaluate(x, y, edges)
            self.assertEqual(result, [left, right, valid, 4 if valid else None])
            cases.append({"a": x, "b": y, "path": edges})
            results.append(result)
        self.assertEqual(proof("Endpoints", cases), results)

    def test_fusion(self):
        self.assertEqual(fuse([1, 2, 3], [4, 2, 3]), [2, 3, 1, 4])
        self.assertEqual(fuse([], [2, 1]), [2, 1])
        self.assertEqual(fragments("Who sent that?"), None)

    def test_audit(self):
        from independent_diagnostic import availability, slots

        cells = list(import_scope("lab", RAW.items()))
        index, _ = ledger("lab", RAW, cells, True)
        self.assertEqual(availability(index, [{5}, {1}], cells)["ordered"], 1)
        self.assertEqual(availability(index, [{1}, {5}], cells)["ordered"], 0)
        shared = availability(index, [{1}, {1}], cells)
        self.assertEqual(
            [shared[x] for x in ("overlap", "full", "distinct", "ordered")],
            [1, 1, 0, 0],
        )
        ranks = {
            "lab-1" + key: {"rrf": v}
            for key, v in zip("QAB", [[1, 5], [1, 5], [1, 5]], strict=True)
        }
        counts = slots(ranks, {"lab-1": [{5}, {1}]}, "rrf", 1)
        self.assertEqual(
            [counts[x] for x in ("whole", "split", "ordered_split")], [1, 0, 0]
        )
        ranks["lab-1B"]["rrf"] = [5, 1]
        counts = slots(ranks, {"lab-1": [{5}, {1}]}, "rrf", 1)
        self.assertEqual(
            [counts[x] for x in ("whole", "split", "ordered_split")], [1, 1, 0]
        )
