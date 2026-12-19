import json
import unittest

from hint_duration import days
from hint_luna import annotation, decode, encode, parse
from hint_panel import ARMS, fields, hint, selection
from neighbor_trial import proof


class Hints(unittest.TestCase):
    def setUp(self):
        self.words = [
            "Mara",
            "paid",
            "for",
            "my",
            "bike",
            "on",
            "TARGET",
            ".",
            "OTHER",
            "12",
        ]
        self.req = annotation(self.words)
        self.obj = {"status": "O", "actor": 1, "action": 2, "a": 5, "b": 0, "c": 10}

    def test_enforce(self):
        raw = json.dumps(self.obj)
        code = encode(self.req, raw)
        self.assertEqual(code, "O|1|2|5|0|10")
        self.assertEqual(decode(self.req, code), self.obj)
        self.assertEqual(
            hint(fields(self.words, self.obj)),
            "status=O actor=Mara action=paid details=bike 12",
        )
        for k, v in (
            ("a", 7),
            ("b", 9),
            ("c", 8),
            ("actor", 10),
            ("action", True),
            ("action", "2"),
            ("status", "DONE"),
            ("actor", -1),
            ("actor", 101),
            ("extra", 0),
        ):
            self.assertIsNone(parse(self.req, json.dumps(self.obj | {k: v})))
        for bad in ("", "{}", "[]", raw + raw, raw[:-1] + ',"actor":2}', "null"):
            self.assertEqual(encode(self.req, bad), "")
        self.assertEqual(hint(fields(self.words, None)), "")

    def test_repeated_and_missing(self):
        obj = self.obj | {"actor": 2, "c": 5, "b": 2}
        self.assertEqual(fields(self.words, obj), ("O", "", "paid", ["bike"]))
        self.assertEqual(
            hint(
                fields(
                    self.words,
                    obj
                    | {"status": "N", "action": 0, "a": 0, "b": 0, "c": 0, "actor": 0},
                )
            ),
            "status=N",
        )

    def test_order_and_budget(self):
        rows = [
            {"window": "Mara paid on TARGET", "prior": "", "attached": "status=O"},
            {"window": "date TARGET", "prior": "", "attached": "status=U"},
        ]
        for arm in ARMS:
            req, _, after = selection(["first", "second"], [rows, []], arm)
            actual = json.loads(req["input"])[0]["choices"]
            self.assertEqual(
                [x["passage"] for x in actual], [x["window"] for x in rows]
            )
            self.assertEqual([x["number"] for x in actual], [1, 2])
            self.assertEqual(len(req["input"]), after)
            self.assertIsNone(parse(req, '{"left":2,"right":1}'))
            self.assertIsNone(parse(req, '{"left":3,"right":0}'))
            self.assertEqual(encode(req, '{"left":2,"right":0}'), "2|0")
        rows[0]["attached"] = "x" * 16000
        data, base, after = selection(["left", "right"], [rows, []], "constrained")
        self.assertGreater(after, 16000)
        self.assertEqual(len(data["input"]), base)
        self.assertEqual(data, selection(["left", "right"], [rows, []], "plain")[0])
        rows[0]["window"] = "x" * 16000
        with self.assertRaises(ValueError):
            selection(["left", "right"], [rows, []], "plain")

    def test_lean(self):
        tests = []
        expected = []
        for n in (5, 15999, 16000, 16001, 18000):
            pools = [
                [
                    {"uid": 1, "passage": "A", "hint": ""},
                    {"uid": 2, "passage": "B", "hint": "x"},
                ],
                [],
            ]
            tests.append({"base": 5, "proposed": n, "pools": pools})
            expected.append(
                [
                    n if n <= 16000 else 5,
                    [[[1, ["A", ""]], [2, ["B", "x" if n <= 16000 else ""]]], []],
                ]
            )
        self.assertEqual(proof("OptionalHints", tests), expected)

    def test_duration(self):
        for raw, expected in (
            ("1 week and 1 day", 8),
            ("8 weeks", 56),
            ("47 days", 47),
            ("0 days", 0),
            ("2 months", None),
            ("1 week or 7 days", None),
            ("at least 7 days", None),
        ):
            self.assertEqual(days("LLM response should state: " + raw), expected)
