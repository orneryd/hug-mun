import unittest

import numpy as np

from state import compact, recurrent, unit


class TestState(unittest.TestCase):
    def test_prefix(self):
        rows = np.eye(4, dtype=np.float32)
        for adaptive in (True, False):
            h = recurrent(rows, adaptive)
            np.testing.assert_array_equal(recurrent(rows[:2], adaptive), h[:2])
            np.testing.assert_array_equal(recurrent(rows[2:], adaptive)[0], rows[2])
        np.testing.assert_allclose(recurrent(rows, True), rows)
        self.assertGreater(recurrent(rows, False)[1, 0], 0)

    def test_pack(self):
        x = unit(np.array([[-1, 0, 1, -1], [0, 0, 0, 0]], np.float32))
        for ternary in (True, False):
            np.testing.assert_allclose(compact(x, ternary), x, rtol=1e-6)
