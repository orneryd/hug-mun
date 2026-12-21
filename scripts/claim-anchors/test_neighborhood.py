import unittest

import numpy as np

from neighborhood import rolling, windows


class TestNeighborhood(unittest.TestCase):
    def test_no_wrap(self):
        x = [4, 2, 3, 0, 9]
        np.testing.assert_allclose(rolling(x, 1), [3, 3, 5 / 3, 4, 4.5])
        np.testing.assert_allclose(rolling(x, 30), [3.6] * 5)
        np.testing.assert_allclose(rolling(x, 0), x)
        with self.assertRaises(ValueError):
            rolling(x, -1)

    def test_vote_requires_two_and_expires(self):
        keys = list("abcdefghij")
        x = np.arange(10.0)
        one = windows(keys, x, {"b"})
        np.testing.assert_array_equal(one["Local"], one["GuidedLocal"])
        two = windows(keys, x, {"a", "b"})
        np.testing.assert_array_equal(
            two["GuidedLocal"] > two["Local"], [True] * 4 + [False] * 6
        )
        np.testing.assert_array_equal(two["Single"], x)
