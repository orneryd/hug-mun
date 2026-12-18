import unittest

from fields_ingest import calendar_fields, import_scope, parse


class Extraction(unittest.TestCase):
    def test_time(self):
        for expr, precision, relation in [
            ("before May 2", "month-day", "before"),
            ("by May 2, 2024", "full", "by"),
            ("in May by May 2", "month-day", "by"),
            ("in May by June 2", "multiple", ""),
            ("on 2024-02-29", "full", "on"),
            ("due on July 3", "month-day", "by"),
            ("by May", "month", "by"),
            ("May 2025", "year-month", ""),
            ("by 2023-02-29", "invalid", "by"),
            ("by March 32", "invalid", "by"),
        ]:
            x = calendar_fields(expr)
            self.assertEqual(
                (x["precision"], x["relation"]), (precision, relation), expr
            )
        self.assertEqual(parse("I will send 3 reports by May 6.")["year"], 0)

    def test_object(self):
        x = parse("Alex plans to ship five library books before May 6.")
        self.assertEqual(
            (x["actor"], x["action"], x["count"], x["object"]),
            ("alex", "ship", 5, "librari book"),
        )
        self.assertTrue(x["plan"])
        self.assertFalse(x["occurred"])
        self.assertFalse(parse("I did not ship 5 books on May 6.")["safe"])
        self.assertTrue(parse("I shipped 3 books on May 6, 2024.")["occurred"])
        self.assertNotEqual(
            x["object"], parse("Alex will ship 5 library tables.")["object"]
        )

    def test_provenance(self):
        s = "I will ship four books by June 1. Sam will ship 3 books before May 6. ->-> 4,2"
        rows = list(import_scope("conversation", [(5, s)]))
        self.assertEqual([r["actor"] for r in rows], ["i", "sam"])
        self.assertEqual(
            [s[r["lo"] : r["hi"]] for r in rows],
            s.split(" ->->")[0].replace(". ", ".|").split("|"),
        )


class Contract(unittest.TestCase):
    def test_independent_fields(self):
        from fields_trial import event, proof, query, select

        ref = query(
            "scope", "when Priya plans to send three brass valves before June 10"
        )
        items = [
            "Priya will send 3 brass valves before June 10, 2027.",
            "Dana will send 3 brass valves before June 10, 2027.",
            "Priya will order 3 brass valves before June 10, 2027.",
            "Priya will send 3 brass hinges before June 10, 2027.",
            "Priya will send 4 brass valves before June 10, 2027.",
            "Priya will send 3 brass valves by June 10, 2027.",
            "Priya will send 3 brass valves before July 10, 2027.",
            "Priya will send 3 brass valves before June 11, 2027.",
            "Priya will send 3 brass valves before June.",
            "Priya will not send 3 brass valves before June 10, 2027.",
        ]
        reports = [event(r) for r in import_scope("scope", enumerate(items, 1))]
        reports += [reports[0] | {"scope": "other"}, reports[0] | {"turn": 0}]
        mask, hits, rival = select(ref, reports)
        self.assertEqual(mask, [True] + [False] * 11)
        self.assertEqual(len(hits), 1)
        self.assertEqual(rival, [])
        self.assertEqual(
            proof(
                "Fields", {"trials": [{"q": ref, "reports": reports}], "windows": []}
            ),
            [[[mask, False]], []],
        )

    def test_elapsed_and_abstention(self):
        from fields_trial import event, gap, proof

        a, b = [
            event(r)
            for r in import_scope(
                "scope",
                [
                    (1, "I collected the permits on February 28, 2024."),
                    (2, "I shipped the boxes on March 2, 2024."),
                ],
            )
        ]
        windows = [{"first": a, "last": b, "blocked": False}]
        windows.extend(
            {"first": a, "last": b | delta, "blocked": False}
            for delta in (
                {"relation": "by"},
                {"relation": "before"},
                {"occurred": False},
                {"plan": True},
                {"year": 0},
                {"precision": "month-day"},
                {"scope": "other"},
                {"turn": 1},
                {"ordinal": 0},
                {"ordinal": 3652060},
                {"ordinal": a["ordinal"] - 1},
            )
        )
        windows.append({"first": a, "last": b, "blocked": True})
        self.assertEqual([gap(**w) for w in windows], [3] + [None] * 12)
        self.assertEqual(
            proof("Fields", {"trials": [], "windows": windows}), [[], [3] + [None] * 12]
        )

    def test_deadline_ambiguity(self):
        from fields_trial import event, query, select

        items = [
            (1, "I will order 3 road signs by April 5."),
            (2, "I will order 5 road signs by April 9."),
        ]
        ref = query("demo", "when I plan to order road signs")
        rows = [event(r) for r in import_scope("demo", items)]
        self.assertEqual(len(select(ref, rows)[2]), 2)
        self.assertFalse(select(ref | {"count": 3}, rows)[2])
        self.assertFalse(select(ref, [rows[0], rows[1] | {"day": 5, "year": 2027}])[2])
