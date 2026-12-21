from itertools import product
from unittest import TestCase

from protect import trade


class TestProtect(TestCase):
    def test_rollback(self):
        fees = {"a": 2, "b": 3, "c": 5, "d": 2}
        score = {"a": 4, "b": 5, "c": 9, "d": 8}
        add, drop, stats = trade(["c", "d"], {"a", "b"}, score, fees, 0, 8)
        self.assertEqual((add, drop), (["d"], ["a"]))
        self.assertEqual(stats["value"], 1)

    def test_small_universe(self):
        fees = {"a": 2, "b": 3, "x": 1, "y": 4}
        for scores in product((1, 3, 5), repeat=4):
            value = dict(zip(fees, scores, strict=True))
            for cap, spare in product(range(6), repeat=2):
                for movable in (set(), {"a"}, {"a", "b"}):
                    add, drop, _ = trade(["x", "y"], movable, value, fees, spare, cap)
                    self.assertTrue(set(drop) <= movable)
                    self.assertLessEqual(sum(fees[k] for k in add), cap)
                    self.assertLessEqual(
                        sum(fees[k] for k in add), spare + sum(fees[k] for k in drop)
                    )
                    if add:
                        self.assertGreater(
                            sum(value[k] for k in add), sum(value[k] for k in drop)
                        )
                    else:
                        self.assertFalse(drop)

    def test_frozen_or_oversize(self):
        fees = {"high": 7, "pinned": 6, "new": 6}
        score = {"high": 9, "pinned": 1, "new": 8}
        for space, cap in ((0, 8), (5, 8), (6, 5)):
            self.assertEqual(
                trade(["new"], {"high"}, score, fees, space, cap)[:2], ([], [])
            )
        self.assertEqual(trade(["new"], set(), score, fees, 6, 6)[:2], (["new"], []))
