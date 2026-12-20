import unittest
from datetime import date

from choice_ingest import split
from event_year import alternatives, clock_reading, consensus, inspect


def claim(i, text):
    return next(x for x in split(i, text) if x["dates"])


def read(*texts):
    return inspect(
        [claim(i, t) for i, t in enumerate(texts)], 0, "Mara collected the bike"
    )


A = "Mara collected the bike on March 7."
B = "Mara collected the bike on March 7, 2024."


class Years(unittest.TestCase):
    def test_witness(self):
        self.assertEqual(read(A, B, B)[:2], ("anchored", [2024, 3, 7]))
        self.assertEqual(read(A, B)[3], [1])
        self.assertEqual(read(B, A)[:2], ("accepted", [2024, 3, 7]))

    def test_not_same(self):
        for text in [
            B.replace("Mara", "Tara"),
            B.replace("bike", "car"),
            B.replace("collected", "sold"),
            B.replace("collected", "will collect"),
        ]:
            self.assertEqual(read(A, text)[:2], ("partial", [0, 3, 7]))
        self.assertEqual(
            inspect([claim(0, A), claim(0, B)], 0, "collected")[0], "partial"
        )

    def test_conflicts(self):
        for text in [B.replace("2024", "2023"), B.replace("March", "May")]:
            self.assertEqual(read(A, B, text)[:2], ("conflict", None))
        self.assertEqual(read(A.replace("collected", "never collected"), B)[1], None)
        self.assertEqual(read(A.replace("collected", "again collected"), B)[1], None)
        self.assertEqual(inspect([claim(0, A)], 0, "scheduled")[0], "role")
        self.assertEqual(inspect([], -1, "collected")[0], "absent")
        self.assertIsNone(consensus([2024], True))
        self.assertIsNone(consensus([]))

    def test_graph_projection(self):
        bank = [claim(1, "Earlier. " + A), claim(2, "Later. " + B)]
        for item in bank:
            item["dates"] = [item["dates"][0][:3]]
        self.assertEqual(inspect(bank, 0, "collected")[:2], ("anchored", [2024, 3, 7]))

    def test_nonzero_offset(self):
        self.assertEqual(read("One. " + A, "Two. " + B)[:2], ("anchored", [2024, 3, 7]))

    def test_calendar(self):
        for p, q, want in [
            ([0, 2, 28], [0, 3, 1], None),
            ([0, 4, 30], [0, 5, 4], 4),
            ([0, 2, 29], [0, 3, 1], 1),
            ([2023, 2, 28], [0, 3, 1], 1),
            ([2023, 2, 1], [0, 2, 29], None),
            ([2023, 12, 31], [2024, 1, 1], 1),
            ([0, 2, 28], [0, 2, 28], 0),
            (None, [0, 1, 1], None),
        ]:
            self.assertEqual(
                consensus(
                    [abs((date(*a) - date(*b)).days) for a, b in alternatives(p, q)]
                ),
                want,
            )

    def test_clock(self):
        def at(text, policy=True):
            return clock_reading(text, 21 * 60, 12, policy)

        self.assertEqual(at("At 9:05 PM.", False), ("selected", 5))
        self.assertEqual(at("At 9:05.", False), ("unspecified", None))
        self.assertEqual(at("At 9:05."), ("selected", 5))
        self.assertEqual(at("At 9:12 AM."), ("outside", None))
        self.assertEqual(at("At 9:13 PM.", False), ("future", None))
        self.assertEqual(at("At 9:13."), ("selected", -707))
        self.assertEqual(at("around 9:05."), ("qualified", None))
        self.assertEqual(at("I heard 9:05."), ("relay", None))
        self.assertEqual(at("At 9:05 or 9:06."), ("conflict", None))
        self.assertEqual(at("Two minutes ago."), ("selected", 10))
        self.assertEqual(at("two minutes back at 9:10."), ("selected", 10))
        self.assertEqual(at("No clock."), ("unknown", None))
        self.assertEqual(clock_reading("11:59 PM", 0, 1, True), ("selected", -1))

    def test_candidate_order(self):
        from event_year_pairs import candidates

        bank = [
            claim(i, t)
            for i, t in enumerate(
                [A, B.replace("Mara", "Mayra"), B.replace("Mara", "Tara")]
            )
        ]
        pairs = candidates(bank, ["collected", "collected"], [[0, 1, 2], [0, 2]])
        self.assertEqual(
            [(i, j) for _, i, j, _, _ in pairs], [(0, 2), (1, 0), (1, 2), (2, 0)]
        )
        self.assertEqual(
            [partial for *_, partial, _ in pairs], [True, True, False, True]
        )
        self.assertEqual(candidates(bank, ["collected", "collected"], [[1], [1]]), [])

    def test_reference_integrity(self):
        import copy

        bank = [claim(1, A), claim(2, B)]
        snapshot = copy.deepcopy(bank)
        self.assertEqual(inspect(bank, 0, "collected")[0], "anchored")
        self.assertEqual(bank, snapshot)
        bank[1]["text"] = B.replace("March", "June")
        self.assertEqual(inspect(bank, 0, "collected")[0], "partial")
