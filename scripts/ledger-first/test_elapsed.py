from datetime import date
from unittest import TestCase

from elapsed import bind, elapsed_clock, permitted, representatives
from event_year import consensus


def solve(a, b, mode="evidence", relation="none", offset=None):
    paths = representatives(a, b)
    days = [abs((date(*x) - date(*y)).days) for x, y in paths]
    return consensus(permitted(a, b, paths, days, relation, offset, mode))


class TestElapsed(TestCase):
    def test_leap(self):
        for year, want in ((0, None), (1900, 1), (2000, 2), (2100, 1)):
            self.assertEqual(solve((year, 2, 28), (0, 3, 1), "same"), want)
        self.assertEqual(solve((0, 2, 29), (0, 3, 1), "same"), 1)
        self.assertIsNone(solve((0, 2, 29), (2023, 3, 1), "same"))

    def test_rollover(self):
        a, b = (0, 12, 31), (0, 1, 2)
        self.assertEqual(solve(a, b, "d7"), 2)
        self.assertIsNone(solve(a, b, "d365"))
        self.assertIsNone(solve(a, b))
        self.assertEqual(solve(a, b, relation="offset", offset=2), 2)
        self.assertIsNone(solve(a, b, relation="offset", offset=1))
        self.assertEqual(solve((2024, 12, 31), (0, 1, 2), "same"), 364)
        self.assertEqual(solve((0, 12, 31), (2025, 1, 2), "d7"), 2)

    def test_missing_evidence(self):
        self.assertIsNone(solve((2024, 3, 16), (0, 3, 18)))
        self.assertEqual(solve((2024, 3, 16), (0, 3, 18), relation="month"), 2)
        self.assertIsNone(solve((2024, 3, 16), (0, 4, 18), relation="month"))
        self.assertEqual(solve((2019, 1, 1), (2021, 1, 1), "d7"), 731)
        self.assertEqual(solve((0, 1, 1), (0, 1, 1), "d7"), 0)
        self.assertIsNone(solve((0, 1, 1), (0, 1, 1), "d365"))

    def test_symmetric(self):
        for a in ((0, 2, 29), (0, 12, 31), (2024, 2, 29)):
            for b in ((0, 2, 28), (0, 3, 1), (0, 1, 1)):
                for mode in ("d7", "d180", "d365", "same"):
                    self.assertEqual(solve(a, b, mode), solve(b, a, mode))

    def test_binding(self):
        for body, expected in [
            ("It began on June 1 and ended June 8.", ("none", None)),
            ("It began June 1 and a week later ended June 8.", ("none", None)),
            ("It began June 1 and one week later ended June 8.", ("offset", 7)),
            (
                "It began June 1 and about 7 days later ended June 8.",
                ("uncertain", None),
            ),
            (
                "I finished June 8, later that month on June 20 I moved.",
                ("month", None),
            ),
            (
                "It started May 1 and finished on June 2 of the same year.",
                ("year", None),
            ),
            ("It started May 1 and 3.5 days later ended May 5.", ("uncertain", None)),
        ]:
            x = {"text": body, "turn": 1, "start": 0, "dates": [0, 1]}
            self.assertEqual(bind(x, x), expected, body)
            self.assertEqual(bind(x, {**x, "turn": 2}), ("separate", None))

    def test_midnight(self):
        self.assertEqual(elapsed_clock("At 11:58 PM", 0, 3, 10), ("selected", [5]))
        self.assertEqual(elapsed_clock("At 11:58", 0, 3, 1440), ("ambiguous", [5, 725]))
        self.assertEqual(elapsed_clock("At 11:58 PM", 0, 8, 10), ("outside", []))
        self.assertEqual(elapsed_clock("Two minutes ago", 0, 3, 10), ("selected", [2]))
        self.assertEqual(
            elapsed_clock("9:00 PM and 9:01 PM", 1260, 3, 10), ("conflict", [])
        )
        self.assertEqual(
            elapsed_clock("I am repeating 9:01 PM", 1260, 3, 10), ("relay", [])
        )
        self.assertEqual(
            elapsed_clock("Around 9:01 PM", 1260, 3, 10), ("qualified", [])
        )
        self.assertEqual(
            elapsed_clock("Reported at 9:01 PM", 1260, 3, 10), ("unknown", [])
        )
        self.assertEqual(
            elapsed_clock("Correction at 9:01 PM", 1260, 3, 10), ("correction", [])
        )

    def test_clock_before_word(self):
        self.assertEqual(
            elapsed_clock("9:10 by the bridge.", 1260, 11, 720), ("selected", [1])
        )


class AnchorFormat(TestCase):
    def test_batch_date(self):
        from elapsed_metadata import readable

        self.assertTrue(readable("March-15-2024"))
        self.assertFalse(readable("February-29-1900"))


class Alternatives(TestCase):
    def test_nearest(self):
        from elapsed_anchor import place

        raw = (0, 1, 2)
        ref = [(5, date(2024, 12, 30))]
        self.assertEqual(place(raw, 6, ref, True), ("absent", []))
        self.assertEqual(place(raw, 6, ref, False), ("placed", [(2025, 1, 2)]))
        self.assertEqual(place(raw, 5, ref, True), ("placed", [(2025, 1, 2)]))
        self.assertEqual(
            place(raw, 6, ref + [(7, date(2026, 1, 3))], False),
            ("ambiguous", [(2025, 1, 2), (2026, 1, 2)]),
        )
        self.assertEqual(
            place((0, 2, 29), 6, [(5, date(2022, 1, 1))], False), ("invalid", [])
        )
        self.assertEqual(
            place((2023, 1, 2), 6, ref, False), ("explicit", [(2023, 1, 2)])
        )

    def test_clock_cut(self):
        from elapsed_anchor import resolve_clock

        x = {"text": "9:02 near the river.", "received": 3}
        self.assertEqual(resolve_clock(x, [(5, 1)], 1260, "arrival"), ("absent", []))
        self.assertEqual(resolve_clock(x, [(5, 1)], 1260, "final"), ("selected", [2]))

    def test_cross(self):
        from elapsed_cross import combinations

        a, b, c, d = (1, 1), (1, 2), (2, 1), (3, 1)
        self.assertEqual(combinations((a, b), (c, d)), [(a, b), (c, d), (a, d), (c, b)])
        self.assertEqual(combinations((a, None), (None, b)), [(a, b)])
        self.assertEqual(combinations((a, a), (a, a)), [])
        self.assertEqual(combinations((a, b), (a, b)), [(a, b)])
