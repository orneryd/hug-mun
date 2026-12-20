import io
import json
import unittest
from types import SimpleNamespace

import numpy as np
from dial_contrast import contrasts
from dial_native import evaluate


class TestContrast(unittest.TestCase):
    def test_intervention(self):
        x, y = contrasts(7, 23, False)
        z, t = contrasts(7, 23, True)
        np.testing.assert_array_equal(y, t)
        i, j = np.arange(len(y)), (y + 1) % 9
        self.assertTrue((z[i, j, 3] == -1).all() and (z[i, y, 3] == 1).all())
        x[i, j, :3] = x[i, y, :3]
        np.testing.assert_array_equal(x, z)

    def test_native_order(self):
        for spread, correct in ((0.04, ["1", "2"]), (0.05, ["2", "1"])):
            for returned in [correct, correct[::-1]]:
                resp = {
                    "Native": ["1", "2"],
                    "Fusion": [0.01, 0.01],
                    "Logits": [0, spread],
                    "Adapted": returned,
                }
                args = {
                    "Weights": [0] * 6 + [1] + [0] * 12,
                    "Documents": [
                        {"ID": "1", "Features": [0] * 5},
                        {"ID": "2", "Features": [spread, 0, 0, 0, 0]},
                    ],
                }
                proc = SimpleNamespace(
                    stdin=io.StringIO(), stdout=io.StringIO(json.dumps(resp))
                )
                if returned == correct:
                    self.assertEqual(evaluate(proc, args), resp)
                else:
                    with self.assertRaises(AssertionError):
                        evaluate(proc, args)
