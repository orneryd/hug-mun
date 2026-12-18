import unittest
from collections import Counter
from itertools import product

from field_history import (
    companion,
    matches,
    parse,
    read,
    report,
    slot,
    snapshot,
    stream,
)
from field_retain import mentions
from neighbor_trial import proof


class Fields(unittest.TestCase):
    def test_visit(self):
        year = slot("room", "arrival", "expected", "year")
        actor = year | {"field": "actor"}
        actual = year | {"track": "observed"}
        log = [
            report(actor, "friend", 1, "Mara"),
            report(year, "note", 1, "2026", False),
            report(year, "friend", 2, "2027"),
            report(year, "friend", 3, "2027"),
            report(year, "calendar", 4, "2027"),
            report(year, "friend", 5, "2028"),
            report(year, "calendar", 6, ""),
            report(actual, "witness", 7, "2029"),
            report(year, "friend", 8, ""),
        ]
        cases = []
        expected = []
        for cut, val in enumerate(
            [
                "unknown",
                "unknown",
                "stated 2027",
                "stated 2027",
                "verified 2027",
                "conflict",
                "stated 2028",
                "stated 2028",
                "unknown",
            ]
        ):
            for k, result in [
                (year, val),
                (actor, "stated Mara" if cut else "unknown"),
                (actual, "stated 2029" if cut >= 7 else "unknown"),
            ]:
                cases.append({"slot": k, "cut": cut, "log": log})
                expected.append([result.partition(" ")[0], result.partition(" ")[2]])
        self.assertEqual(expected, proof("FieldHistory", cases))
        self.assertEqual(expected, [read(**c) for c in cases])

    def test_grid(self):
        k = slot("room", "payment", "observed", "fee")
        cases = []
        for change, origin, attested, value, cut in product(
            [
                {},
                {"scope": "B"},
                {"event": "C"},
                {"field": "note"},
                {"track": "expected"},
            ],
            ["", "A", "B"],
            [True, False],
            ["", "10", "20"],
            range(4),
        ):
            log = [
                report(k, "A", 1, "10"),
                report(k | change, origin, 2, value, attested),
            ]
            cases.append({"slot": k, "cut": cut, "log": log})
        self.assertEqual(360, len(cases))
        self.assertEqual(proof("FieldHistory", cases), [read(**c) for c in cases])
        with self.assertRaises(ValueError):
            slot("room", "", "observed", "year")

    def test_bindings(self):
        q = parse("room", "I repaired my red bike", "D|1|2|4,5|0|0|0")
        x = parse("room", "I repaired my red bike at home", "D|1|2|4,5|0|999|0")
        self.assertTrue(matches(q, x))
        self.assertEqual(x["places"], [])
        self.assertFalse(matches(q, x | {"places": x["items"]}))
        self.assertFalse(matches(q, x | {"content": ["bike"]}))
        self.assertIsNone(parse("room", "She repaired my bike", "D|1|2|4|0|0|0"))
        self.assertIsNone(parse("room", "I will repair my bike", "D|1|3|5|0|0|0"))
        self.assertIsNone(parse("room", "I will repair my bike", "P|1|3|5|0|0|0"))
        self.assertIsNone(parse("room", "I repaired my bike", "D|2|1|4|0|0|0"))
        self.assertFalse(matches(q | {"numbers": ["12"]}, x | {"numbers": ["120"]}))

    def test_no_automatic_merge(self):
        x = parse("room", "I fixed the bike", "D|1|2|4|0|0|0") | {
            "turn": 8,
            "month": "4",
            "day": "9",
            "year": "2026",
        }
        y = x | {"turn": 4, "year": ""}
        self.assertEqual(companion(x, [y]), y)
        self.assertIsNone(companion(x, [y, y | {"turn": 3}]))
        for change in [
            {"year": "2027"},
            {"turn": 9},
            {"scope": "other"},
            {"content": ["april", "9"]},
            {"status": "P"},
            {"verb": "sell"},
        ]:
            self.assertIsNone(companion(x, [y | change]))

    def test_span_order(self):
        text = "I repaired my bike"
        core = parse("room", text, "D|1|2|4|0|0|0")
        x = {
            "quote": text,
            "scope": "room",
            "key": "x",
            "turn": 8,
            "month": 3,
            "day": 4,
            "year": 0,
            "method": "neighbor",
            "sources": [("x", text), ("y", "On March 4")],
        }
        rows = stream(x, core)
        first, last = [snapshot(x, core, rows, cut, [], Counter()) for cut in (1, 2)]
        self.assertEqual(
            (first["month"], last["month"], last["day"], last["year"]),
            ("", "3", "4", ""),
        )
        self.assertEqual(first["subject"], last["subject"])
        self.assertNotIn("4", first["numbers"])
        self.assertEqual(last["numbers"], ["4"])
        self.assertTrue(all(read(r["slot"], 2, rows)[0] != "verified" for r in rows))

    def test_unassigned(self):
        text = "On May 4 I scheduled a visit for May 7, 2026. February 30 was a typo."
        self.assertEqual(
            [(text[a:b], m, d, y) for a, b, m, d, y in mentions(text)],
            [("May 4", 5, 4, 0), ("May 7, 2026", 5, 7, 2026)],
        )
