"""Deterministic read tests. Authored parser probes run separately."""

import unittest

from dated_clause import read
from read_rows import arms, extra


class Read(unittest.TestCase):
    def test_may(self):
        for possible in (True, False):
            text = (
                "They may finish on May 4." if possible else "They finished on May 4."
            )
            verb = "finish" if possible else "finished"
            tokens = [[0, "They", "they", "PRP", "nsubj", 2 if possible else 1]]
            if possible:
                tokens.append([5, "may", "may", "MD", "aux", 2])
            i = len(tokens)
            tokens.extend(
                [
                    [
                        text.index(verb),
                        verb,
                        "finish",
                        "VB" if possible else "VBD",
                        "ROOT",
                        i,
                    ],
                    [text.index("on "), "on", "on", "IN", "prep", i],
                    [text.index("May"), "May", "May", "NNP", "pobj", i + 1],
                    [text.index("4"), "4", "4", "CD", "nummod", i + 2],
                ]
            )
            r = read(
                [
                    "a",
                    "date",
                    0,
                    "unknown",
                    "role_open",
                    "missing_year",
                    text,
                    text.index("May"),
                    text.index("4") + 1,
                ],
                tokens,
            )
            self.assertEqual(
                (r["mode"], r["role"]),
                ("conditional", "scheduled")
                if possible
                else ("statement", "completed"),
            )
            self.assertIsNone(r["value"])
            self.assertIn("bind_event", r["needs"])
            self.assertEqual(r["subjects"], [[0, 4, "they"]])

    def test_budgets(self):
        f = [["a", "date", None, "scheduled", "question"] for _ in range(27)]
        f[6][3:] = ["occurred", "statement"]
        arm = arms(list(range(27)), f, ["occurred"])
        self.assertEqual(arm["keep"], [0, 1, 2, 3, 4])
        self.assertEqual(arm["statement"], [6])
        self.assertEqual(arm["role_first"], [6, 0, 1, 2, 3])
        self.assertEqual(arm["reserve"], [0, 1, 2, 3, 6])
        f[6][3] = "unknown"
        f[25][3] = "occurred"
        self.assertEqual(arms(list(range(27)), f, ["occurred"])["reserve"], arm["keep"])
        self.assertEqual(arms([], f, [])["statement"], [])

    def test_added_addresses(self):
        self.assertEqual(
            extra(["u1"], ["u1", "u3"], ["u1", "u4", "u4", "u5"]),
            {"lexical": ["u3"], "typed": ["u4"]},
        )
        self.assertEqual(extra(["u1"], ["u1"], ["u2"]), {"lexical": [], "typed": []})
