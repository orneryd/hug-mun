"""Invented contrasts. A structural reply can decline, postpone or misunderstand."""

import sys
import unittest
from collections import Counter
from pathlib import Path

from measure import save

from contacts import assess
from contained import remove
from reply_search import adjacent, focus, label, route
from reply_windows import expand

CASES = [
    ("What color is my bicycle?", "Your bicycle is purple.", True),
    ("How much was the chain?", "The chain was $18.", True),
    ("When is the train leaving?", "The train leaves at noon.", True),
    ("Who repaired the wheel?", "Mara did.", True),
    ("Where is the repair shop?", "Across from the station.", True),
    ("Recommend a route across town.", "Try the river route.", True),
    ("What color is my bicycle?", "I cannot determine the bicycle color.", False),
    ("How much was the chain?", "I will check the chain tomorrow.", False),
    ("When is the train leaving?", "Which train are you asking about?", False),
    ("Who repaired the wheel?", "The wheel is in the garage.", False),
    ("Where is the repair shop?", "Could you clarify which repair shop?", False),
    ("Recommend a route across town.", "The kettle is hot.", False),
]


def contrasts(out):
    counts = Counter()
    for request, reply, expected in CASES:
        predicted = label(request, reply) == "response"
        counts[expected, predicted] += 1
    save(
        out / "controls.csv",
        [
            {
                "addresses_request": int(e),
                "predicted_response": int(p),
                "count": counts[e, p],
            }
            for e in (False, True)
            for p in (False, True)
        ],
    )


class Dialogue(unittest.TestCase):
    def test_cut(self):
        t = [
            {"role": role, "content": "same"}
            for role in (
                "user",
                "assistant",
                "assistant",
                "user",
                "report",
                "user",
                "assistant",
            )
        ]
        self.assertEqual(adjacent(t, 1), set())
        self.assertEqual(adjacent(t, 6), {(1, 2)})
        self.assertEqual(adjacent(t, 7), {(1, 2), (6, 7)})
        t[1]["content"] = " "
        self.assertEqual(adjacent(t, 7), {(6, 7)})

    def test_no_answer(self):
        self.assertEqual(
            route({"u1": (1, "", "Hello", "")}, "hello", ["u1"], [], None)["Joint"], []
        )
        self.assertEqual(label(*CASES[6][:2]), "uncertain")
        self.assertEqual(label(*CASES[0][:2]), "response")

    def test_focus(self):
        text = "Other filler. " * 30 + " A green bicycle."
        i = focus(text, {"green"}, set(), 48)
        self.assertIn("green", text[i : i + 48])
        self.assertTrue(0 < i <= len(text) - 48)

    def test_containment(self):
        bank = {
            "u1": [
                (0, len(t), t)
                for t in ("old blue bicycle", "blue bicycle", "never", "2024")
            ],
            "u3": [(0, 7, "bicycle")],
        }
        old = {
            "rows": [
                [k, i, 0, len(t)]
                for k, v in bank.items()
                for i, (_, _, t) in enumerate(v)
            ]
        }
        self.assertEqual(remove(bank, old), [1])

    def test_contact(self):
        rows, d = assess([{"a": 1}, {"a": 1}], [(0,), (1,)])
        self.assertEqual(d, "impossible")
        self.assertEqual(rows[0]["unresolved"], 1)
        rows, d = assess([{"a": 1}, {"a": 2}], [(0,), (1,)])
        self.assertEqual((d, rows[-1]["unresolved"]), (1, 0))

    def test_windows(self):
        keys = list("abcdef")
        positions = {k: i for i, k in enumerate(keys)}
        self.assertEqual(expand(keys, positions, list("fae"), [0, -1, 1]), list("fea"))
        self.assertEqual(expand(keys, positions, [], [0, -1, 1]), [])


if __name__ == "__main__":
    contrasts(Path(sys.argv[1]))
