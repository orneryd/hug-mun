"""Synthetic boundary tests, independent of BEAM reference fields."""

import unittest
from dataclasses import replace
from itertools import permutations

from intake import extract, parse
from ledger import at, domain, example
from request import compile_request
from results import render
from select_rows import Bank, prefix_role


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.h = example()
        self.key = self.h[0].slot

    def test_repeat_is_one_origin(self):
        r = at(self.h, self.key, 2, 5)
        self.assertEqual(
            (r["status"], r["value"], r["support"][0]["claims"]),
            ("single_origin", None, ["a", "quote"]),
        )

    def test_history_independent_of_storage_order(self):
        for h in permutations(self.h):
            for k, status, value in [
                (0, "absent", None),
                (3, "corroborated", "Cedar"),
                (4, "conflict", None),
                (6, "corroborated", "Cedar"),
                (9, "single_origin", None),
                (20, "stale", None),
            ]:
                r = at(h, self.key, k, 5)
                self.assertEqual((r["status"], r["value"]), (status, value))
        self.assertEqual(at(self.h, self.key, 8, 5)["retired"], ["c"])
        self.assertEqual(at(self.h, self.key, 4, 5)["alternatives"], ["Cedar", "Maple"])

    def test_narrow_correction(self):
        self.h[-1] = replace(self.h[-1], start=5, stop=7)
        for t, want in [
            (2, "absent"),
            (3, "conflict"),
            (5, "corroborated"),
            (7, "conflict"),
            (10, "absent"),
        ]:
            self.assertEqual(at(self.h, self.key, 6, t)["status"], want)

    def test_review(self):
        for edit in [
            {"origin": "other"},
            {"authorized": False},
            {"replaces": "z"},
            {"start": 1},
            {"received": 4},
        ]:
            r = at([*self.h[:-1], replace(self.h[-1], **edit)], self.key, 6, 5)
            self.assertEqual(
                (r["status"], r["value"], r["retired"]), ("review", None, [])
            )
        other = replace(self.h[-1], uid="e", value="Bay", received=7)
        self.assertEqual(at([*self.h, other], self.key, 7, 5)["status"], "review")

    def test_isolation(self):
        self.assertEqual(at(self.h, "other", 7, 5)["status"], "absent")
        with self.assertRaises(ValueError):
            at([*self.h, self.h[0]], self.key, 6, 5)
        with self.assertRaises(ValueError):
            at([replace(self.h[0], stop=2)], self.key, 6, 5)

    def test_joint(self):
        pairs = [("v1", 4), ("v2", 5)]
        self.assertEqual(domain(pairs)["alternatives"], pairs)
        self.assertEqual(domain([])["status"], "inconsistent")
        self.assertIsNone(domain(pairs)["value"])
        self.assertEqual(domain([4, 4])["value"], 4)


class RequestTests(unittest.TestCase):
    def test_subject(self):
        for ids in [[], ["a", "b"]]:
            self.assertEqual(
                compile_request("Where was it?", 3, {"it": ids})["status"],
                "resolve_identity",
            )
        self.assertEqual(
            compile_request("Where was the repair?", 4, {"the repair": ["a"]})[
                "params"
            ],
            {"slot": "a", "known": 4, "field": "place"},
        )
        self.assertEqual(
            compile_request("Why was it?", 3, {})["status"], "clarify_operation"
        )
        with self.assertRaises(ValueError):
            compile_request("When was it?", -1, {})

    def test_value_scope(self):
        self.assertEqual(
            [r[1] for r in extract("I spent £5,200.00, $1, and 12 hours.")],
            ["£5,200.00", "$1", "12 hours"],
        )
        self.assertEqual(list(extract("I spent $12,34.")), [])
        (row,) = extract("I never arrived on March 2, can you help?")
        self.assertEqual(
            (row[3], row[4], prefix_role(["r1", *row])),
            ("qualified", "missing_year", "unknown"),
        )
        self.assertEqual(row[5][row[6] : row[7]], "March 2")
        self.assertEqual(parse("How much did I spend?")["field"], "quantity")

    def test_omissions_and_qualifications(self):
        req = parse("When did the repair happen?")["requests"][0]
        fields = [
            ["r" + str(i), *next(extract(f"The repair might be on March {i}."))]
            for i in range(1, 9)
        ]
        fields[0][4] = "report_clock"
        options = Bank(fields).query(req, "date", ["r2"], ["r2", "r3"])
        self.assertEqual(
            [options[k]["total"] for k in ("base", "guided", "all")], [1, 2, 7]
        )
        answer = render(req, options["all"], fields)
        self.assertEqual((answer["omitted"], answer["value"]), (2, None))
        for row in answer["rows"]:
            self.assertIn("supply_year", row["needs"])
            self.assertIn("bind_event", row["needs"])
            self.assertIn("qualified", row["needs"])
        self.assertEqual(
            render(req, {"picks": [], "total": 0, "distinct": 0, "omitted": 0}, fields)[
                "next"
            ],
            "find_source",
        )

    def test_local_cue_does_not_change_status(self):
        for phrase, role in [
            ("The visit was scheduled for", "scheduled"),
            ("The repair was completed on", "completed"),
            ("Is the payment due by", "deadline"),
            ("The repair was not completed on", None),
            ("If the repair was completed on", None),
            ("Was the repair completed by", None),
        ]:
            row = ["r8", *next(extract(f"{phrase} May 3, can you check?"))]
            r = render(
                {"roles": ["completed"]},
                {"picks": [0], "total": 1, "distinct": 1, "omitted": 0},
                [row],
            )
            self.assertIsNone(r["value"])
            obj = r["rows"][0]
            self.assertEqual(obj["role"], "unknown")
            self.assertIn("qualified", obj["needs"])
            cue = obj["provisional"]
            if role:
                self.assertEqual(
                    (cue["suggested_role"], cue["status"]), (role, "unconfirmed")
                )
                self.assertEqual(obj["quote"][cue["start"] : cue["end"]], cue["cue"])
            else:
                self.assertIsNone(cue)

    def test_paging_keeps_order(self):
        req = parse("When was the repair?")["requests"][0]
        f = [
            ["r" + str(i), *next(extract(f"The repair was on June {i}."))]
            for i in range(1, 12)
        ]
        bank = Bank(f)
        first = bank.query(req, "date", [], ["r9"])["all"]
        all_matches = bank.query(req, "date", [], ["r9"], limit=None)["all"]
        self.assertEqual(first["picks"], all_matches["picks"][:5])
        self.assertEqual(len(set(all_matches["picks"])), 11)
        self.assertEqual(first["picks"][0], 8)
