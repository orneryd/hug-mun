import unittest

import numpy as np
from dial_gate import gate, speaker, verb
from dial_rank import feature_rows, rank
from dial_train import gradient, histories, logits, softmax


class TestDials(unittest.TestCase):
    def test_gradient(self):
        x, y = histories(11, 16)
        p = np.linspace(-1, 1, 19)

        def loss(t):
            a, b, _ = logits(x, t)
            return 0.0015 * (t @ t) - sum(
                np.log(softmax(z)[np.arange(len(y)), y]).mean() for z in (a, b)
            )

        delta = 1e-5
        estimate = [
            (loss(p + d) - loss(p - d)) / (2 * delta) for d in np.eye(19) * delta
        ]
        np.testing.assert_allclose(gradient(x, y, p), estimate, rtol=0, atol=1e-8)

    def test_rank(self):
        v = {1: [0] * 6, 2: [1] * 6, 3: [1] * 6, 4: [0] * 6}
        rows = feature_rows(
            v, dict.fromkeys(v, 0), 1, {1: False, 2: True, 3: True, 4: False}
        )
        self.assertEqual([r["uid"] for r in rows], [1, 2, 3])
        self.assertEqual(
            [r["ranks"] for r in rows], [[1, 0, 0, 0], [0, 1, 1, 1], [0, 1, 1, 1]]
        )
        self.assertEqual(set(rank(None, {}, {}, {}, 0, {}, [], {}).values()), {0})

    def test_gate(self):
        def lookup(word):
            return verb([word], {"action": [1]})

        self.assertEqual(lookup("met"), lookup("meeting"))
        self.assertNotEqual(lookup("joined"), lookup("attended"))
        self.assertNotEqual(lookup("hosted"), lookup("attended"))
        self.assertEqual(gate(3, 4, *([True] * 5))[1], [3, False])
        self.assertEqual(gate(0, 4, *([True] * 5))[1], [4, True])
        for i in range(5):
            flags = [j != i for j in range(5)]
            self.assertEqual(gate(0, 4, *flags)[1], [0 if i < 3 else 4, False])

    def test_attribution(self):
        self.assertEqual(speaker("my", "My bike broke.", "a"), "a")
        self.assertNotEqual(speaker("i", "I rode.", "a"), speaker("i", "I rode.", "b"))
        for pronoun, text in [
            ("we", "We rode."),
            ("i", 'Jo said "I rode."'),
            ("i", "‘I rode.’"),
            ("my", "Someone wrote my name."),
            ("she", "She rode."),
        ]:
            self.assertIsNone(speaker(pronoun, text, "a"))
        self.assertIsNone(speaker("i", "I rode.", None))
