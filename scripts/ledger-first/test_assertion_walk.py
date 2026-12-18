import unittest
from copy import deepcopy
from itertools import product
from typing import ClassVar

from assertion_ledger import collect
from assertion_walk import evaluate, insert, select
from endpoint_refs import fragments
from fields_ingest import import_scope
from neighbor_trial import proof

Q = "How many days between when I started testing and when we deployed software?"
S = "I started testing on June 1. It lasted two weeks. We deployed software the following day."
F = "I started testing on February 28, 2024. We deployed software on March 2, 2024."


def build(raw):
    if isinstance(raw, str):
        raw = {1: raw}
    rows = list(import_scope("lab", raw.items()))
    return collect("lab", raw, rows)


def query(raw, mode="linked", question=Q):
    index = build(raw)[0]
    return select("lab", fragments(question), [list(index)] * 2, index, mode)


class Walk(unittest.TestCase):
    def test_cache(self):
        import json

        from assertion_trial import serialize

        raw = build(S)[0][1][-1]
        item = serialize(raw | {"keys": {("stage", "2")}})
        self.assertEqual(item, json.loads(json.dumps(item)))

    def test_story(self):
        i, edges, _, _ = build(S)
        self.assertEqual([x["method"] for x in i[1]], ["direct", "duration", "offset"])
        self.assertEqual([x["ordinal"] for x in i[1]], [0] * 3)
        self.assertEqual([x["pos"] for x in i[1]], [0, 14, 15])
        self.assertEqual(len(edges), 2)
        case, picks = query(S)
        self.assertEqual(evaluate(case), 15)
        self.assertIsNone(evaluate(query(S, "assertions")[0]))
        self.assertEqual(proof("AssertionWalk", [case]), [15])
        packet = {"question": Q, "evidence": "[Turn 1] " + S}
        self.assertIn("15", insert(packet, picks, 15)["evidence"])
        for text in (S.replace("two weeks", "one week"), S + "x" * 16000):
            short = packet | {"evidence": "[Turn 1] " + text}
            self.assertEqual(insert(short, picks, 15), short)
        self.assertEqual(build(S.replace("software ", ""))[0][1][-1]["pos"], 15)

    def test_shared(self):
        self.assertIsNone(evaluate(query(F, "turns")[0]))
        self.assertEqual(evaluate(query(F, "assertions")[0]), 3)
        self.assertEqual(
            evaluate(query({3: F.split(". ")[1], 5: F.split(". ")[0]}, "turns")[0]), 3
        )
        self.assertIsNone(evaluate(query(F.replace(", 2024", ""))[0]))
        self.assertIsNone(evaluate(query(F.replace("March 2", "February 27"))[0]))

    def test_neighbor(self):
        s = F.replace(" on February", ". That was on February")
        self.assertIsNone(evaluate(query(s, "assertions")[0]))
        self.assertEqual(evaluate(query(s)[0]), 3)
        self.assertFalse(build("I started testing. June 1. We deployed software.")[0])
        self.assertFalse(build("June 1. I started testing. June 2.")[0])
        self.assertFalse(build({1: "I started testing.", 3: "That was on June 1."})[0])

    def test_invalid(self):
        for s in (
            "I planned testing on June 1.",
            "I started testing by June 1.",
            "Time anchor June 1.",
            "I started testing on February 30.",
            "I started testing on June 1 or June 2.",
            "I started testing on June 1. It lasted two months.",
            "I started testing on June 1. It lasted roughly two weeks.",
            "I started testing on June 1. It lasted two weeks less than planned.",
            "I started testing on June 1. We waited. It lasted two weeks.",
            "I started testing on June 1. We deployed software 1.5 days later.",
            "I started testing on June 1. We deployed software 2 business days later.",
            "I started testing on June 1. We deployed software -2 days later.",
            "If I started testing on June 1. It lasted two weeks.",
        ):
            with self.subTest(s=s):
                self.assertFalse(build(s)[1])
        self.assertIsNone(
            evaluate(query(F.replace("started testing", "planned testing"))[0])
        )
        self.assertIsNone(
            evaluate(query(F + " I started testing on February 28, 2024.")[0])
        )
        self.assertIsNone(
            evaluate(
                query(
                    F.replace("testing", "testing $3,200"),
                    question=Q.replace("testing", "testing $1,200"),
                )[0]
            )
        )

    def test_grid(self):
        case, _ = query(S)
        cases = []
        for invalid in product((False, True), repeat=7):
            t = deepcopy(case)
            if invalid[0]:
                t["a"]["ambiguous"] = True
            if invalid[1]:
                t["b"]["occurred"] = False
            if invalid[2]:
                t["loB"] = t["loA"]
            if invalid[3]:
                t["path"][0]["scope"] = "other"
            if invalid[4]:
                t["path"][-1]["days"] = 2
            if invalid[5]:
                t["path"][-1]["supported"] = False
            if invalid[6]:
                t["path"] = t["path"][1:]
            self.assertEqual(evaluate(t), None if any(invalid) else 15)
            cases.append(t)
        self.assertEqual(proof("AssertionWalk", cases), [evaluate(c) for c in cases])


class Rival(unittest.TestCase):
    q = "How many days between when I met my tutor at school and when I submitted my physics paper?"
    raw: ClassVar[dict[int, str]] = {
        1: "I baked bread for my tutor, Lee, and I met her at school on February 1, 2023.",
        3: "I met him at work on May 4, 2022.",
        5: "I met them at work on July 2, 2021.",
        7: "I submitted my physics paper on February 8, 2023.",
    }

    def test_unqualified_tie(self):
        self.assertEqual(evaluate(query(self.raw, question=self.q)[0]), 7)

    def test_bind(self):
        def linked(raw):
            idx = build(raw)[0]
            return evaluate(
                select(
                    "lab", fragments(self.q), [list(idx)] * 2, idx, "linked", source=raw
                )[0]
            )

        self.assertEqual(linked(self.raw), 7)
        for prefix in (
            "my doctor, Lee,",
            "my tutor, Lee, and my doctor, Robin,",
            "my tutor, Lee, and Robin,",
            "someone",
            "my tutor, Lee.",
        ):
            self.assertIsNone(
                linked(self.raw | {1: self.raw[1].replace("my tutor, Lee,", prefix)})
            )
        self.assertIsNone(linked(self.raw | {9: self.raw[1]}))
        self.assertIsNone(
            linked(self.raw | {9: self.raw[1].replace("February 1", "January 28")})
        )
