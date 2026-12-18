import unittest
from itertools import product
from pathlib import Path

from attribute_gate import assess, decision, index, mentions
from attribute_trial import STATES, transfer
from clauses import csv_rows
from neighbor_trial import proof
from semantic_ingest import prepare, verify

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "notes/ai-generated/temporal-attributes/transfer.csv"
)


def check(*texts):
    raw = dict(enumerate(texts, 1))
    rows = [
        a
        for t, s in raw.items()
        for a in mentions("x", t, s, "guarded")
        if a["kind"] != "request"
    ]
    found, groups = index([x | {"id": i} for i, x in enumerate(rows)], raw)
    return assess(found[0], found[1], groups)


class TestAttributes(unittest.TestCase):
    p = "Now that I finished task 9, part 3.4 on May 1, what comes next?"
    r = "I completed task 9, part 3.4 on May 1."

    def test_transfer(self):
        expected = {x["case"]: x["target"] for x in csv_rows(FIXTURE)}
        self.assertEqual(len(expected), 18)
        for key, raw, rows, _ in transfer(FIXTURE):
            found, peers = index(rows, raw)
            self.assertEqual(
                STATES[decision(assess(found[0], found[1], peers), "S")[2]],
                expected.pop(key),
                key,
            )
        self.assertFalse(expected)

    def test_clipped_failure(self):
        raw = {1: self.p, 2: self.r.replace("3.4", "3.40")}
        items = [
            x
            for k, text in raw.items()
            for x in mentions("x", k, text, "guarded")
            if x["kind"] != "request"
        ]
        for full, want in [(False, 2), (True, 0)]:
            found, g = index([x | {"id": i} for i, x in enumerate(items)], raw, full)
            self.assertEqual(decision(assess(found[0], found[1], g), "S")[2], want)
        self.assertEqual(found[1]["slots"]["part"], "3.40")

    def test_sentence_limit(self):
        e = check(self.p, self.r + " I started part 9.7 on June 7.")
        self.assertEqual(decision(e, "S")[2:], [2, True])
        self.assertEqual(decision(e, "U")[2:], [2, False])

    def test_rivals_and_denials(self):
        e = check(self.p, self.r, "I completed task 9.")
        self.assertEqual(e["rivals"], 1)
        self.assertEqual(decision(e, "S")[2:], [1, False])
        a = "Now that I repaired my green bike, what comes next?"
        b = "I fixed my green bicycle."
        denied = check(a, b, "I never fixed my green bicycle.")
        self.assertTrue(denied["denied"])
        self.assertEqual(decision(denied, "S")[2:], [0, False])

    def test_scope(self):
        e = check(self.p, self.r)
        self.assertTrue(e["independent"])
        for k, v in [
            ("independent", False),
            ("anchored", False),
            ("unresolved", True),
            ("rivals", 2),
        ]:
            self.assertEqual(decision(e | {k: v}, "S")[2:], [1, False])
        self.assertEqual(decision(e | {"denied": True}, "S")[2:], [0, False])

    def test_old_parser_distinguishes_no_week(self):
        _, raw, rows, _ = next(x for x in transfer(FIXTURE) if x[0] == "unknown_time")
        p, r = prepare(rows, raw)
        self.assertTrue(verify(p, r, [r], "S")[0]["joint"])
        found, g = index(rows, raw)
        self.assertEqual(decision(assess(found[0], found[1], g), "S")[2:], [1, False])

    def test_grid(self):
        batch = []
        outputs = []
        for a, b, required, deny, rivals, unknown, vote in product(
            ("", "1", "2"),
            ("", "1", "2"),
            (True, False),
            (True, False),
            (0, 1),
            (True, False),
            ("S", "U", "D"),
        ):
            f = {"name": "id", "left": a, "right": b, "required": required}
            e = {
                "independent": True,
                "anchored": True,
                "fields": [f],
                "denied": deny,
                "rivals": rivals,
                "unresolved": unknown,
            }
            answer = decision(e, vote)
            blocked = deny or bool(a and b and a != b)
            pending = unknown or rivals or (required and (bool(a) != bool(b)))
            want = 0 if blocked else (1 if pending else 2)
            self.assertEqual(answer[2:], [want, want == 2 and vote == "S"])
            batch.append({"e": e, "vote": vote})
            outputs.append(answer)
        self.assertEqual(len(batch), 432)
        self.assertEqual(proof("Attributes", batch), outputs)
