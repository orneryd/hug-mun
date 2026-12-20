import unittest

from session_gap import day, missing, period, prioritize
from session_gap_police import distinguishes, minimum


class SessionGapTests(unittest.TestCase):
    def test_explicit_closed_interval(self):
        a, b = day("2024-02-29"), day("2024-03-01")
        self.assertEqual(b, a + 1)
        self.assertEqual(period("between Feb 29, 2024 and March 1, 2024"), (a, b))
        self.assertEqual(period("From 2024-02-29 through 2024-02-29?"), (a, a))
        for bad in (
            "from 2023-02-29 to 2024-03-01",
            "from 2024-03-01 to 2024-02-29",
            "from 2024-02-29 to 2024-03-01 or 2025-04-01",
            "from yesterday to March 1, 2024",
        ):
            self.assertIsNone(period(bad))

    def test_tier_and_balance(self):
        heads = {k: k for k in "abcdef"}
        heads["f"] = "b"
        stamps = {"a": (1, 5), "b": (1, 5), "c": (2, 0), "d": (3, 9), "e": (3, 9)}
        keys = list("afbcde")
        self.assertEqual(prioritize(keys, heads, stamps, (8, 9)), list("decafb"))
        self.assertEqual(prioritize(keys, heads, stamps, None), keys)
        # b's member f has been seen, but the opening b is still eligible.
        self.assertEqual(missing(keys, ["a", "f"], heads, stamps, None), list("cdbeaf"))
        self.assertEqual(
            missing(keys, ["a", "f"], heads, stamps, (9, 9)), list("decbaf")
        )
        ids = {k: k for k in range(250)}
        self.assertEqual(
            missing(list(ids), [], ids, {k: (k, 0) for k in ids}, None),
            list(range(192)),
        )

    def test_minimum(self):
        cases = [(a + b * 2, (a, 1 - a, b, 0)) for a in range(2) for b in range(2)]
        self.assertEqual(minimum(cases, 4), (0, 2))
        self.assertFalse(distinguishes(cases, [0, 1]))
        self.assertIsNone(minimum(cases, 2))
        self.assertEqual(minimum([(1, (0,)), (1, (1,))], 1), ())
        with self.assertRaises(ValueError):
            minimum([], 1)
