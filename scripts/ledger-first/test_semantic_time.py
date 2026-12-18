"""No labels or model access are required for the time-ranking boundaries."""

import unittest

from semantic_time import bonuses, features, mentioned, pack, window


class TimeTest(unittest.TestCase):
    def test_unknown_and_ambiguous(self):
        self.assertIsNone(mentioned("We met yesterday."))
        self.assertIsNone(mentioned("2024-02-30"))
        self.assertIsNone(mentioned("2024-02-01 and 2024-02-03"))
        self.assertIsNone(window("When was it?"))
        self.assertIsNone(window("2023-03-02 to 2023-05-04 and 2023-07-02"))
        self.assertEqual(bonuses(None, (5, 8)), (0.0, 0.0))

    def test_range(self):
        a = mentioned("March 11, 2026")
        b = mentioned("2026-03-12")
        self.assertEqual(window("From March 11, 2026 to March 12, 2026"), (a, b))
        self.assertEqual(window("On 2026-03-12"), (b, b))
        for day in (a, b):
            clock, exact = bonuses(day, (a, b))
            self.assertAlmostEqual(clock, 1.0)
            self.assertEqual(exact, 1.0)
        self.assertAlmostEqual(bonuses(a - 1, (a, b))[0], bonuses(b + 1, (a, b))[0])
        self.assertEqual(bonuses(b + 1, (a, b))[1], 0.0)
        self.assertGreater(bonuses(a - 1, (a, b))[0], bonuses(a - 7, (a, b))[0])
        self.assertEqual(features(a), features(a + 360))
        for delta in (90, 180, 360):
            self.assertEqual(bonuses(b + delta, (a, b)), (0.0, 0.0))

    def test_pool(self):
        old = (list(range(96)), [102, 103])
        paths = {i: {"Quote": "bicycle" if i == 102 else "other"} for i in range(131)}
        index = {i: [i] for i in paths}
        index[101] = [101, 102]
        groups = pack(paths, old, [1, 101, 100, *range(104, 131)], index, "my bicycle")
        self.assertEqual(groups[0], list(range(72)))
        self.assertEqual(groups[1][:2], [102, 100])
        self.assertEqual(len(groups[1]), 24)
        self.assertEqual(groups[2], list(range(72, 96)))
        self.assertEqual(groups[3], [103])
        self.assertEqual(len(set().union(*groups)), sum(map(len, groups)))
