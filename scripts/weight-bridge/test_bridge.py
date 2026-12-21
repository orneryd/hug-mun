import unittest

import mlx.core as mx
import numpy as np

from decode import a8, steer, ternary
from free import boosts, offsets
from recurrent import scan, serial


class Bridge(unittest.TestCase):
    def test_projection(self):
        head = np.eye(3, dtype=np.float32)
        h = np.array([3, 1, 2], dtype=np.float32)
        original = head.copy()
        y = steer(head, h, [[0, 1, 0], [5, 0, 8]])
        np.testing.assert_allclose(
            y, [[3, 1, 2], [3, 3, 2], [5, 1, 2], [3, 3, 2], [5, 1, 2]], atol=1e-6
        )
        np.testing.assert_array_equal(head, original)
        np.testing.assert_array_equal(
            steer(head, h, [[0, 3, 2], [0, 3, 2]]), np.tile(h, (5, 1))
        )

    def test_quantizers(self):
        x = mx.array([[-2.0, 0.0, 2.0, 0.0], [0.0, 0.0, 0.0, 0.0]])
        np.testing.assert_allclose(np.asarray(ternary(x)), np.asarray(x) / 4)
        np.testing.assert_allclose(np.asarray(a8(x)), np.asarray(x))
        np.testing.assert_allclose(np.asarray(a8(x * 0)), np.zeros((2, 4)))

    def test_scan(self):
        rng = np.random.default_rng(17)
        for n in (1, 2, 5, 10, 129):
            x = mx.array(rng.normal(size=(3, n, 6)).astype("float32"))
            f = mx.array(rng.uniform(size=(3, n, 6)).astype("float32"))
            np.testing.assert_allclose(
                np.asarray(scan(x, f)), np.asarray(serial(x, f)), atol=1e-6
            )

    def test_prefix(self):
        paths = [[1, 3], [1, 3], [1, 2]]
        scores = [0, 1.7, 2]
        self.assertEqual(offsets(paths, scores, []), {1: 2})
        self.assertEqual(offsets(paths, scores, [1]), {3: 1.7, 2: 2})
        self.assertEqual(offsets(paths, scores, [1, 3]), {})
        self.assertEqual(offsets(paths, scores, [0]), {})
        self.assertEqual(boosts([]).shape, (4, 0))
        np.testing.assert_array_equal(boosts([[2, 1, 1]]), np.zeros((4, 1)))
