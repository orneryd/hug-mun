import unittest

from follow import competing, project
from report_refs import reference
from retrieve import bindings, describe


class Fields(unittest.TestCase):
    def test_dispute_is_field_specific(self):
        reports = {
            k: {"text": t, "fields": [{"key": "my fee"}]}
            for k, t in [
                ("u1", "My fee is $5. My fare is $5."),
                ("u2", "My fee is $6."),
            ]
        }
        links, slots = bindings(reports, [["u2", "u1", "my fee"]])
        self.assertEqual(links, {"u1": [0], "u2": [0]})
        self.assertEqual(slots, {"u1": [(10, 12, 0)], "u2": [(10, 12, 0)]})
        text = reports["u1"]["text"]
        for start, expected in [(10, [0]), (25, [])]:
            x = ["u1", start, start + 2, "USD", "5", [], True, [], 0, len(text), "$5"]
            row = describe(1, x, text, [], 0, len(text), set(), set(), slots["u1"])
            self.assertEqual(row["challenges"], expected)
            self.assertEqual(row["status"], "unverified")
            self.assertTrue(row["qualified"])

    def test_same_source(self):
        self.assertEqual(
            competing("My fee is $5. My fee is $6."), {"my fee": [[10, 12], [24, 26]]}
        )
        self.assertEqual(competing("My fee is $5. My fee is $5."), {})

    def test_missing_year_and_outside_heads(self):
        text = "Mara left May 9"
        x = ["u1", 10, 15, "calendar", "?-5-9", [], False, [[0, 4]], 0, 15, "May 9"]
        row = describe(
            0,
            x,
            text,
            [[0, 15, 5, 9, "leave", [0, 4], [], []]],
            10,
            15,
            {"mara", "left"},
            {"when"},
            [],
        )
        self.assertTrue(row["partial_year"])
        self.assertEqual(
            [row[k] for k in ("heads", "actions", "features")], [[], [], [2, 0, 0, 0]]
        )
        with self.assertRaises(AssertionError):
            describe(0, x, text, [], 11, 15, set(), set(), [])

    def test_cursor_and_absent(self):
        text = "$5 $6 $7 $8"
        fields = [
            ["u1", n, n + 2, "USD", text[n + 1], [], False, [], 0, 11, text[n : n + 2]]
            for n in range(0, 11, 3)
        ]
        rows = [[i, *x[:5], x[6], x[10]] for i, x in enumerate(fields)]
        ans = {
            "windows": [["u1", 0, 11]],
            "visible": list(range(4)),
            "dispute_links": {},
        }
        rest = ({"values": fields}, {"u1": []}, {"u1": {"text": text}}, {"u1": []}, {})
        result = project("price", ans, rest[0], rows, *rest[1:])
        self.assertIsNone(result["decision"])
        self.assertEqual(
            [[r["value"] for r in p] for p in result["pages"]], [["5", "6", "7"], ["8"]]
        )
        with self.assertRaises(AssertionError):
            project("price", ans, rest[0], rows[:-1], *rest[1:])

    def test_reference(self):
        self.assertIsNone(reference("r02", "r01", {"r01"}))
        self.assertIsNone(reference("r01", "r01", {"r01"}))
        self.assertEqual(reference("r01", "r02", {"r01", "r02"}), "r01")


class FollowUp(unittest.TestCase):
    def test_frozen_parent_order_and_cap(self):
        from expand import refill

        base = list(range(48))
        self.assertEqual(refill(base, []), base)
        self.assertEqual(refill(base, [1, 2, 60, 60]), [*base[:24], 60, *base[24:47]])
        self.assertEqual(
            refill(base, list(range(60, 72))),
            [*base[:24], *range(60, 68), *base[24:40]],
        )
