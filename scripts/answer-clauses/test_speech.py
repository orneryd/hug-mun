"""Handwritten English checks. Targets indicate a relevant response, never truth."""

import sys
import unittest
from pathlib import Path

from measure import save
from reply_search import adjacent, label
from test_dialogue import CASES
from witness import inputs

from clarifications import extract, statement, tests
from speech import analyze, best, center

ADDED = [
    (
        "How much was the chain?",
        "The chain cost $18. Would you like the receipt?",
        True,
    ),
    ("When does the train leave?", "Correction, it leaves at noon.", True),
    ("Who signed?", "I did.", True),
    ("Where did you leave the bike?", "Behind the station.", True),
    ("When does the store close?", "At sunset.", True),
    ("Did the train leave?", "The platform is empty and its lights are off.", True),
    ("When is the train due?", "I will check if it arrives at noon.", False),
    ("How much did the chain cost?", "I have 2 bicycles.", False),
    ("When was the visit?", "The report was printed on Friday.", False),
    ("Who signed it?", "Could you ask Mara?", False),
    (
        "How much did the repair cost?",
        "Great question! I cannot tell if it was $18.",
        False,
    ),
    ("When is the train due?", "Thanks. The train is blue.", False),
]


def controls(s, notes, out):
    reports = inputs(notes, s / "repeated-events-v1/windows")[3]
    records = [{"role": "report", "content": r["text"]} for r in reports]
    assert len(records) == 20 and all(not adjacent(records, i) for i in range(21))
    rows = []
    for group, cases in (("prior", CASES), ("added", ADDED)):
        for i, (q, r, expected) in enumerate(cases):
            chosen = best(analyze(q, r), set())
            rows.append(
                {
                    "group": group,
                    "case": i + 1,
                    "expected": int(expected),
                    "old": int(label(q, r) == "response"),
                    "new": int(chosen is not None),
                    "role": chosen.kind if chosen else "held",
                }
            )
    save(out / "controls.csv", rows)


class Speech(unittest.TestCase):
    def test_question_and_price(self):
        q, r, _ = ADDED[0]
        acts = analyze(q, r)
        self.assertEqual([a.kind for a in acts], ["answer", "clarify"])
        self.assertEqual(r[acts[0].start : acts[0].stop], "The chain cost $18.")

    def test_price(self):
        text = "  The chain cost $18.25.\nActually, $17.25."
        a, b = analyze("How much?", text)
        self.assertEqual(text[a.start : a.stop], "The chain cost $18.25.")
        self.assertEqual(best((a, b), set()), b)
        self.assertEqual(center(text, b, set()), b.start)

    def test_defer(self):
        q, r, _ = ADDED[6]
        self.assertIsNone(best(analyze(q, r), set()))

    def test_strict(self):
        for key, r in tests("r01", ("v1", 4), ("v2", 5)).items():
            expected = {"verified_input": ("v1", 4), "false_direct": ("v2", 5)}.get(key)
            self.assertEqual(extract("r01", r, "strict"), expected)
        self.assertIsNone(extract("r02", statement("r01", ("v1", 4)), "strict"))

    def test_no_semantic_guarantee(self):
        q, r, _ = ADDED[7]
        self.assertIsNotNone(best(analyze(q, r), set()))

    def test_unasked(self):
        self.assertEqual(analyze("Nice bicycle.", "It cost $18.")[0].kind, "unbound")


if __name__ == "__main__":
    controls(*map(Path, sys.argv[1:]))
