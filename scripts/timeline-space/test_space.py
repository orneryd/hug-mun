"""Synthetic round-trip, ordering and revision tests."""

import unittest

from copy_line import shorten
from layout import queue
from legend import (
    PREFIX,
    TITLE,
    append,
    cost,
    display,
    expand,
    inspect,
    key_for,
    prepare,
    render,
)
from revision import decision


class TestPresentation(unittest.TestCase):
    def test_exact_context(self):
        text = PREFIX + "not at home = unknown\n↩0001\n"
        compressed = render(text, ["at home = unknown"])
        self.assertIn("not §A", compressed)
        self.assertEqual(expand(compressed), text)
        self.assertEqual(expand(text), text)

    def test_literal_marker(self):
        self.assertEqual(key_for(PREFIX + "§B is literal\n"), [])
        with self.assertRaises(ValueError):
            expand(TITLE + "§A=cat\n§A=dog\n" + PREFIX + "§A\n")
        with self.assertRaises(ValueError):
            expand(TITLE + "§A=§B\n" + PREFIX + "§A\n")

    def test_complete_addition(self):
        phrase = "The service advisor corrected the previously reported repair time"
        bank = {
            f"u{n}": [[0, len(t), t]]
            for n, t in enumerate(
                [f"{phrase} for ticket number {i}" for i in range(50)]
                + ["No payment.", "§A was a label."],
                1,
            )
        }
        old = {
            "mode": "repeat",
            "rows": [[k, 0, 0, x[0][1]] for k, x in list(bank.items())[:50]],
            "new": [],
        }
        prep = prepare(bank, old)
        page, r = append(bank, old, prep, [("u52", 0), ("u51", 0)])
        self.assertEqual(r["added"], 1)
        self.assertEqual(page["rows"][:-1], old["rows"])
        self.assertEqual(inspect(bank, page)[2]["u51"], [(0, 11, "No payment.")])
        self.assertLessEqual(cost(display(bank, page["rows"], page["words"])), prep[0])
        self.assertIs(append(bank, old, prep, [])[0], old)

    def test_alternating_intervals(self):
        r = {
            "rows": [("u9", 0), ("u8", 0), ("u1", 0)],
            "paths": [(("u2", 1), ("u9", 0), "nearby")],
            "flat": [0],
            "joint": [0],
            "slots": {"u9": 1, "u8": 1, "u1": 0},
        }
        self.assertEqual(queue(r, "Pair"), [("u9", 0), ("u1", 0), ("u8", 0)])
        self.assertEqual(queue(r, "unreserved"), r["rows"])
        r["joint"] = []
        self.assertEqual(queue(r, "Pair"), queue(r, "independent"))

    def test_no_forced_agreement(self):
        self.assertEqual(decision([]), "unknown")
        self.assertEqual(decision([("x", 10, "W"), ("y", 12, "Z")]), "disputed")
        self.assertEqual(decision([("x", 12, "W"), ("y", 12, "Z")]), "12")

    def test_copy_alignment(self):
        example = {
            "plain": PREFIX + "prior\n▶one long phrase only\nnext\n",
            "legend": TITLE
            + "§A=one long phrase\n"
            + PREFIX
            + "prior\n▶§A only\nnext\n",
            "target": "one long phrase only",
        }
        self.assertEqual(
            shorten(example)["three"], "prior\n▶one long phrase only\nnext"
        )
        self.assertIsNone(
            shorten({**example, "plain": PREFIX + "▶one long phrase only\nnext\n"})
        )
