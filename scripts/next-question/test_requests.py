from itertools import combinations
from unittest import TestCase

from questions import minimum
from split import choose, contrasts
from wording import matches, render, request


class Requests(TestCase):
    def test_evidence(self):
        self.assertEqual(minimum([], 2), ())
        self.assertIsNone(minimum([set()], 1))
        self.assertIsNone(minimum([{2, 4}, {1}], 2))
        self.assertEqual(minimum([{2, 4}, {1, 4}], 1), (4,))
        self.assertEqual(minimum([{2, 4}, {1, 4}], 2), (1, 2, 4))
        with self.assertRaises(ValueError):
            minimum([], 0)

    def test_delivery(self):
        for pair in combinations(range(1, 6), 2):
            line = render(pair)
            a, b = request(pair)
            self.assertTrue(matches(line, pair))
            self.assertFalse(
                matches(line.replace(f"{a} and {b}", f"{b} and {a}"), pair)
            )
            self.assertFalse(matches(line.split("?")[0] + "?", pair))
            self.assertFalse(matches(line + " Try Q7.", pair))
            self.assertFalse(matches("I think I know. " + line, pair))
        for pair in [(0, 4), (2, 2), (3, 1), (3, 6)]:
            with self.assertRaises(ValueError):
                render(pair)

    def test_marginal(self):
        self.assertEqual(choose([], []), [])
        self.assertEqual(choose([0, 1, 2, 3], [{1}, {1, 2}, {3}, {3}]), [1, 2, 0, 3])
        self.assertEqual(choose([1, 0], [set(), set()]), [1, 0])

    def test_contrast(self):
        bank = {k: [(0, 0, ""), (0, 0, "")] for k in "abc"}
        cues = {k: [[], [(0, 0, k)]] for k in bank}
        obs = {k: [[], []] for k in bank}
        pairs = [(k, 0, 1) for k in bank]
        known = {"a": {1, ("action", "a")}, "b": {1}, "c": {2}}
        self.assertEqual(
            contrasts(bank, cues, obs, pairs, known), [set(), {("a", "b")}, set()]
        )
        cues["a"][0] = [(0, 0, "b")]
        self.assertEqual(
            contrasts(bank, cues, obs, pairs, known), [set(), set(), set()]
        )
