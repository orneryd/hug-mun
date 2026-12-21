import random
import unittest

from grade_units import matches, maximum
from inspect_edges import less_broad
from mention_view import axis, report_view
from segments import encode, partition


class Units(unittest.TestCase):
    def test_exhaustive(self):
        rng = random.Random(125)

        def brute(options, end=0):
            if not options:
                return 0
            return max(
                [brute(options[1:], end)]
                + [1 + brute(options[1:], b) for a, b in options[0] if a >= end]
            )

        for _ in range(600):
            options = [
                [
                    tuple(sorted(rng.sample(range(9), 2)))
                    for _ in range(rng.randrange(4))
                ]
                for _ in range(rng.randrange(1, 7))
            ]
            self.assertEqual(maximum(options), brute(options))

    def test_overlap(self):
        self.assertEqual(maximum([[(0, 11)], [(6, 11)]]), 1)
        self.assertEqual(maximum([[(0, 6)], [(6, 11)]]), 2)
        self.assertEqual(maximum([[(0, 5), (5, 8)]]), 1)
        self.assertEqual(maximum([[(10, 12)], [(0, 5)]]), 1)

    def test_fragment(self):
        text = "Éva paid. Green bicycle."
        parts = partition(text, [[0, 8, 4, 8]])
        self.assertEqual("".join(text[a:b] for a, b, _ in parts), text)
        self.assertEqual(parts, [[0, 9, [4]], [9, len(text), []]])
        records = [
            (0, 20, "hotel booking train journey", False, True),
            (0, 10, "hotel booking", True, False),
            (10, 20, "train journey", False, False),
        ]
        self.assertEqual(
            matches(["hotel booking", "train journey"], records),
            {"report": 1, "action": 1, "passage": 2, "only_units": 2},
        )

    def test_scope(self):
        text = "I left after I paid. What next?"
        rel = [15, 2, 7, 12, "after", ["review"]]
        self.assertFalse(less_broad(text, rel, [0, 20]))
        self.assertEqual(less_broad(text, rel, [0, len(text)]), {"review"})
        self.assertEqual(
            less_broad(text, rel[:-1] + [["review", "negative_cue"]], [0, 20]),
            {"negative_cue"},
        )

    def test_axes(self):
        text = "I left after I paid."
        frame = [
            [0, 6, 2, 6, "leave", [], [], []],
            [7, 19, 15, 19, "pay", [], [], ["embedded"]],
        ]
        rel = [[15, 2, 7, 12, "after", "VBD", "VBD"]]
        data = encode(text, frame, rel, [])
        report = report_view("u1", text, data, [])
        self.assertEqual(report["relative"][0]["from_unit"], 1)
        self.assertEqual(report["relative"][0]["to_unit"], 0)
        self.assertEqual(report["relative"][0]["status"], "reported")
        self.assertEqual(
            report_view("u1", text, data, ["u3"])["relative"][0]["status"], "review"
        )
        self.assertIsNone(axis([report])["decision"])
        frame[0][-1] = ["modal_cue"]
        self.assertEqual(encode(text, frame, rel, [])["edges"][0][-1], ["modal_cue"])

    def test_calendar(self):
        rows = [
            {
                "source": f"u{i}",
                "relative": [],
                "calendar": [
                    {
                        "predicate": 4,
                        "day": "2024-02-01",
                        "role": role,
                        "status": "reported",
                    }
                ],
            }
            for i, role in enumerate(["occurred", "completed", "completed"])
        ]
        self.assertEqual(
            axis(rows)["by_day"],
            [
                ["completed", "2024-02-01", [("u1", 4), ("u2", 4)]],
                ["occurred", "2024-02-01", [("u0", 4)]],
            ],
        )
