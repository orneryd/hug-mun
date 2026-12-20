"""Constructed contrasts, independent of benchmark labels."""

import unittest
from itertools import product

import numpy as np
from activity_action import modes, pair, primary, release, verify
from activity_vectors import mix, rank
from comparable import signature


class Tests(unittest.TestCase):
    def test_actions(self):
        cases = []
        for expected, a, b, actor, theme, direct in [
            (False, "joined", "attended", "Jo", "club", True),
            (False, "booked", "visited", "Jo", "clinic", True),
            (True, "joined", "join", "Jo", "club", True),
            (False, "joined", "joined", "Sam", "club", True),
            (False, "joined", "joined", "Jo", "music", True),
            (False, "joined", "joined", "Jo", "club", False),
        ]:
            code = {"action": [2], "theme": [3, 4]}
            q = ["Jo", a, "evening", "club"]
            s = [actor, b, "evening", theme]
            x = (primary(q, code), "", "jo")
            y = (primary(s, code), "", actor.casefold())
            p = pair(
                {"": 0}, signature(q, code), signature(s, code), x, y, direct, y[0]
            )
            self.assertTrue(p["activity"])
            self.assertEqual(modes(p)[2][1], expected)
            cases.append(p)
        verify(cases, [])

    def test_bind(self):
        cases = []
        for v, w, c, ok in product(range(3), range(3), range(3), (True, False)):
            p = {
                "activity": True,
                "veto": False,
                "request": {"primary": v, "secondary": 1},
                "observed": {"primary": w, "secondary": 1},
                "direct": ok,
                "claim": c,
                "actor": True,
                "objectOK": True,
            }
            cases.append(p)
            self.assertEqual(modes(p)[1][1], ok and (v or 1) == (w or 1) == c)
        choices = [[1, [1, 2]], [1, [2]], [1, [1]], [0, []], [1, [1, 1]]]
        self.assertEqual(
            [release(*r) for r in choices], [False, False, True, False, False]
        )
        verify(cases, choices)

    def test_matrix(self):
        x = np.eye(3)
        y = mix(x)
        self.assertTrue(np.allclose(y, (x + 1) / np.sqrt(6)))
        self.assertTrue(np.allclose(mix(x[::-1]), y[::-1]))
        x[1:] = 0
        self.assertTrue(np.array_equal(x, mix(x)))
        self.assertEqual(rank(x, {1: (x, x), 2: (x, x)}), [0, 0, 0])
        self.assertEqual(rank(x, {1: (x, x)}), [1, 1, 1])
        self.assertEqual(rank(x * 0, {1: (x, x)}), [0, 0, 0])
