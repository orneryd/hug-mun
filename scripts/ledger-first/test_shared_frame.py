"""Contract and end-to-end checks for grounded frame retrieval."""

import os
import unittest
from datetime import date
from pathlib import Path

from client import DB
from neighbor_trial import proof
from shared_frame import Store, frame, positions, prioritize, specific, unique

S = "I met Mara at the library on March 4, 2025."
Q = "When did I meet Mara at the library?"
CODE = "D|1|2|0|3|6|8,9,10"
QUERY = "D|3|4|0|5|8|0"
SOURCE = {
    "scope": "one",
    "actor": "i",
    "action": "met",
    "method": "direct",
    "safe": True,
    "occurred": True,
    "planned": False,
    "ordinal": date(2025, 3, 4).toordinal(),
}


class TestShared(unittest.TestCase):
    def test_source_bound(self):
        row, why = frame("one", S, CODE, source=SOURCE)
        self.assertEqual(why, "ok")
        self.assertEqual(row["dated"], SOURCE["ordinal"])
        for k, v in [
            ("scope", "two"),
            ("method", "neighbor"),
            ("actor", "she"),
            ("safe", False),
            ("action", "paid"),
            ("planned", True),
        ]:
            self.assertIsNone(frame("one", S, CODE, source=SOURCE | {k: v})[0])
        self.assertEqual(
            frame("one", S, CODE, source=SOURCE | {"ordinal": 1})[0]["dated"], 0
        )
        self.assertFalse(
            frame("one", "She met Mara at the library on March 4, 2025.", CODE)[0]
        )
        self.assertFalse(frame("one", "I never met Mara.", "D|1|3|0|4|0|0")[0])
        self.assertFalse(frame("one", "I plan to meet Mara.", "D|1|4|0|5|0|0")[0])
        self.assertFalse(frame("one", S, "P|1|2|0|3|6|8,9,10")[0])

    def test_ranges(self):
        for code in (
            "",
            "bad",
            "D|1|1|0|0|0|0",
            "D|1|2|3|3|0|0",
            "D|1|2|0|0|0|10",
            "D|1|2|0,3|0|0|0",
        ):
            self.assertIsNone(positions(code, ["a", "b", "c"]))
        row = frame("one", Q, "D|3|4|0|5|0|0")[0]
        self.assertFalse(specific(row))
        self.assertFalse(specific(frame("one", "I paid.", "D|1|2|0|0|0|0")[0]))

    def test_roles(self):
        row = frame("one", S, CODE, source=SOURCE)[0] | {"turn": 9}
        q = frame("one", Q, QUERY)[0] | {"turn": 0}
        self.assertTrue(specific(q))
        self.assertEqual(unique(q, [row], True), 9)
        self.assertEqual(unique(q, [row, row], True), 9)
        self.assertEqual(unique(q, [row, row | {"turn": 5}], True), 0)
        self.assertEqual(prioritize([3, 4, 9], 9), [9, 3, 4])
        self.assertEqual(prioritize([3, 4, 9], 5), [3, 4, 9])
        for field in ("scope", "subject", "verb", "status"):
            self.assertEqual(unique(q, [row | {field: "x"}], False), 0)
        for field in ("items", "others", "places", "dates", "numbers"):
            self.assertEqual(unique(q | {field: ["unseen"]}, [row], True), 0)
        swapped = row | {"places": row["others"], "others": row["places"]}
        self.assertEqual(unique(q, [swapped], True), 0)

    def test_live(self):
        lab = Path(os.environ["FRAME_LAB"])
        q = frame("one", Q, QUERY)[0] | {"turn": 0}
        row = frame("one", S, CODE, source=SOURCE)[0] | {"turn": 9}
        changes = [
            {},
            {"turn": 8},
            {"places": []},
            {"others": []},
            {"status": "P"},
            {"scope": "two"},
            {"subject": "another"},
            {"verb": "write"},
            {"turn": 7},
        ]
        rows = [row | delta | {"uid": str(i)} for i, delta in enumerate(changes)]
        with DB(lab / "ledgerprobe", lab / "frame-test.log") as db:
            store = Store(db)
            store.put(rows)
            self.assertEqual(len(store.find(q, [8, 9], False)), 4)
            self.assertEqual(len(store.find(q, [8, 9], True)), 2)
            self.assertEqual(len(store.find(q, [9], True)), 1)
            self.assertEqual(len(store.find(q | {"numbers": ["4"]}, [8, 9], True)), 2)
            self.assertFalse(
                store.find(q | {"numbers": ["4"], "items": ["4"]}, [8, 9], True)
            )
            self.assertFalse(store.find(q | {"numbers": ["17"]}, [8, 9], True))
        cases = []
        values = []
        for strict in (False, True):
            for field in ("items", "others", "places", "dates", "numbers"):
                for question in (q, q | {field: ["other"]}, q | {"complete": False}):
                    for pool in [[], [row, row], rows, *[[r] for r in rows]]:
                        ranks = [3, 9, 8]
                        pick = unique(
                            question, [x for x in pool if x["turn"] in ranks], strict
                        )
                        cases.append(
                            {
                                "request": question,
                                "strict": strict,
                                "pool": pool,
                                "ranks": ranks,
                            }
                        )
                        values.append([pick or None, prioritize(ranks, pick)])
        self.assertEqual(proof("SharedFrame", cases), values)
        self.assertEqual(len(cases), 360)


class TestSparse(unittest.TestCase):
    def test_resolution(self):
        from frame_dates import canonical, normalized_date, validate

        for literal, expected in [
            ("March 4", "--03-04"),
            ("March 4, 2024", "2024-03-04"),
            ("Feb 29", "--02-29"),
            ("Feb 29, 2023", "U"),
            ("May 2025", "2025-05"),
            ("May", "--05"),
            ("04/03", "U"),
            ("two weeks later", "+P14D"),
            ("about two weeks later", "U"),
        ]:
            self.assertEqual(canonical(literal), expected)
        self.assertEqual(validate("Feb 29", "2024-02-29"), "U")
        self.assertEqual(validate("May 2025", "2025-05-01"), "U")
        text = "I met Mara on Mar 4."
        code = "D|1|2|0|3|0|5,6"
        row = frame("one", text, code)[0]
        self.assertEqual(normalized_date(row, text, code, {"Mar 4": "2024-03-04"}), row)
        normalized = normalized_date(row, text, code, {"Mar 4": "--03-04"})
        self.assertEqual(normalized["dates"], ["month=3", "day=4"])
        full = normalized_date(frame("one", S, CODE)[0], S, CODE, {})
        self.assertEqual(full["dates"], ["year=2025", "month=3", "day=4"])
        self.assertEqual(unique(normalized, [full | {"turn": 7}], True), 7)
        self.assertEqual(unique(full, [normalized | {"turn": 8}], True), 0)

    def test_anchor(self):
        from frame_dates import derive

        a = {
            "uid": "x",
            "turn": 1,
            "kind": "stated",
            "date": "2024-02-20",
            "scope": "one",
        }

        def apply(pool, offset="+P14D"):
            return derive("two weeks later", offset, "one", "x", 2, pool)

        self.assertEqual(
            apply([a]),
            {
                "date": "2024-03-05",
                "kind": "inferred",
                "offset": "+P14D",
                "origin": "x",
            },
        )
        self.assertIsNone(apply([a], "+P2D"))
        for pool in [
            [],
            [a, a],
            [a | {"uid": "other"}],
            [a | {"scope": "other"}],
            [a | {"kind": "inferred"}],
            [a | {"turn": 3}],
            [a | {"date": "--02-20"}],
            [a | {"date": "9999-12-31"}],
        ]:
            self.assertIsNone(apply(pool))
        self.assertEqual(
            derive("two days before", "-P2D", "one", "x", 2, [a])["date"], "2024-02-18"
        )


class TestCorroboration(unittest.TestCase):
    def test_origin_and_cutoff(self):
        from frame_expect import supported

        s = {
            "scope": "trip",
            "subject": "m",
            "event": "e1",
            "verb": "arriv",
            "status": "P",
            "literal": "--03-04",
            "tick": 1,
            "origin": "chat",
            "attested": True,
            "clock": "15:00",
        }
        calendar = s | {"origin": "calendar", "tick": 2, "literal": "2027-03-04"}
        self.assertIsNone(supported(s, [calendar], 0))
        self.assertEqual(supported(s, [calendar], 1)["view"], "--03-04")
        self.assertEqual(
            supported(s, [calendar, calendar], 2),
            {
                "original": "--03-04",
                "view": "2027-03-04",
                "basis": "corroborated",
                "support": ["calendar"],
            },
        )
        for k, v in [
            ("event", "e2"),
            ("scope", "else"),
            ("subject", "jo"),
            ("verb", "pay"),
            ("status", "D"),
            ("origin", "chat"),
            ("attested", False),
            ("clock", "16:00"),
            ("literal", "2027-03-05"),
        ]:
            self.assertEqual(supported(s, [calendar | {k: v}], 2)["view"], "--03-04")
        second = calendar | {"origin": "invitation", "literal": "2028-03-04", "tick": 3}
        self.assertEqual(supported(s, [calendar, second], 3)["view"], "--03-04")
        self.assertEqual(supported(s, [calendar, second], 2)["view"], "2027-03-04")
        self.assertEqual(supported(s, [calendar, second], 3)["basis"], "conflict")
        self.assertEqual(s["literal"], "--03-04")

    def test_tense(self):
        from frame_expect import explicit_head

        people = {"jo": "id"}
        self.assertEqual(
            explicit_head("Jo will visit the clinic.", "D|1|3|5|0|0|0", people),
            ("id", "visit", "P"),
        )
        self.assertEqual(
            explicit_head("When did Jo visit the clinic?", "D|3|2|6|0|0|0", people),
            ("id", "visit", "D"),
        )
        for text in (
            "Jo will not visit.",
            "Jo will visit if ready.",
            "Jo will visit at 1 PM and leave at 2 PM.",
            "Jo may visit.",
            "Jo will never visit.",
            "Jo will visit at 4 PM or 5 PM.",
        ):
            self.assertIsNone(explicit_head(text, "D|1|3|0|0|0|0", people))
