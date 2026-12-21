import json
import tempfile
import unittest
from pathlib import Path
import numpy as np
from panel import panel
from policy import choose, observe, pack, unpack, FIELDS
from stress import compact, expand
from replay import checked
from report import report, parse, grade
from learn import decide


class Claims(unittest.TestCase):
    def test_freeze(self):
        cases = panel()
        self.assertEqual(
            cases,
            list(
                map(
                    json.loads,
                    Path(__file__).with_name("panel.jsonl").read_text().splitlines(),
                )
            ),
        )
        self.assertEqual(len({c["question"] for c in cases}), 24)
        for first, second in zip(cases[::2], cases[1::2]):
            self.assertEqual(first["question"], second["question"])
            self.assertNotEqual(first["key"][0], second["key"][0])
        for c in cases:
            rows = [r for r in c["rows"] if r["recorded"] <= c["request"]["known"]]
            self.assertEqual(len(rows), len({r["id"] for r in rows}))
            self.assertEqual(
                observe(c["request"], rows), observe(c["request"], c["rows"][::-1])
            )
            d = decide(rows, **c["request"])
            self.assertEqual([d["basis"], d["values"]], c["key"][1:])

    def test_no_word_signal(self):
        for c in panel():
            req = c["request"]
            rows = c["rows"]
            alternate = [
                dict(r, quote="unrelated", predicate="n4", document="new") for r in rows
            ]
            self.assertEqual(
                observe(req, rows), observe(dict(req, predicate="n4"), alternate)
            )

    def test_missing_and_revision(self):
        c = panel()[6]
        a, b = sorted(c["rows"], key=lambda r: r["recorded"])
        self.assertEqual(observe(c["request"], [a, b])["multiple"], 0)
        self.assertEqual(observe(c["request"], [b])["orphan"], 1)
        self.assertEqual(observe(c["request"], [dict(a, until=None)])["missing"], 1)
        self.assertEqual(observe(c["request"], [a, a])["incomplete"], 1)

    def test_override_and_reread(self):
        c = panel()[11]
        w = np.zeros((len(FIELDS), 4), int)
        self.assertEqual(choose(observe(c["request"], c["rows"]), w), "?")
        w[0, 0] = 1
        r = checked(w, c["request"], c["rows"], lambda: c["rows"])
        self.assertTrue(r["overridden"])
        self.assertEqual(
            (r["action"], r["values"], r["basis"]), ("clarify_conflict", [], ["r", "w"])
        )
        with self.assertRaises(ValueError):
            checked(w, c["request"], c["rows"], lambda: [])

    def test_codec(self):
        rng = np.random.default_rng(9)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "policy.bin"
            for b, levels in [(1, [-1, 1]), (2, [-1, 0, 1]), (8, range(-127, 128))]:
                x = rng.choice(levels, (len(FIELDS), 4))
                p.write_bytes(pack(x, b))
                np.testing.assert_array_equal(x, unpack(p, b))
            p.write_bytes(b"\xff" * 10)
            with self.assertRaises(ValueError):
                unpack(p, 2)
            with self.assertRaises(ValueError):
                unpack(p, 8)
            raw = compact(x)
            np.testing.assert_array_equal(expand(raw), x - x.min(axis=1, keepdims=True))
            with self.assertRaises(ValueError):
                expand(raw + b"\x00")
            with self.assertRaises(ValueError):
                expand(raw[:-1])

    def test_scoring(self):
        self.assertEqual(
            [parse(s) for s in ["A", "AB", "D. fix", "unclear", "B ask"]],
            ["A", "?", "D", "?", "B"],
        )
        result = grade(list("AADACCCC"), list("ADCC"))
        self.assertEqual(
            (result["both"], result["pairs"], result["false_answer"]), (3, 1, 1)
        )
        p = (
            Path(__file__).resolve().parents[2]
            / "notes/ai-generated/claim-policy/results"
        )
        self.assertEqual(report(p), json.loads((p / "summary.json").read_text()))
