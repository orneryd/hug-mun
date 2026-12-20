import unittest
from itertools import product

from align import choose
from intake import late, patterns
from specific import numbers, weight


class Ordering(unittest.TestCase):
    def test_compare_exhaustive(self):
        for mode in ("forward", "reuse", "reverse"):
            for turns in product(((1, 2), (2, 1), (3, 1), (2, 3)), repeat=4):
                options = []
                for picks in product((0, 1, None), repeat=len(turns)):
                    selected = [
                        t[p] for p, t in zip(picks, turns, strict=True) if p is not None
                    ]
                    if mode == "reverse":
                        selected = selected[::-1]
                    if selected != sorted(selected) or (
                        mode != "reuse" and len(set(selected)) != len(selected)
                    ):
                        continue
                    options.append(
                        (
                            sum(12 // (1 + p) for p in picks if p is not None),
                            len(selected),
                            tuple(-4 if p is None else -p for p in picks),
                            picks,
                        )
                    )
                self.assertEqual(choose(turns, mode), max(options)[-1])

    def test_skip(self):
        self.assertEqual(choose([(5,), (2,), (3,)], "forward"), (None, 0, 0))
        self.assertEqual(choose([(5,), (2,), (3,)], "independent"), (0, 0, 0))
        with self.assertRaises(ValueError):
            choose([[]], "forward")
        with self.assertRaises(ValueError):
            choose([(1,)], "unknown")

    def test_partial_numbers(self):
        self.assertTrue(
            {"#2", "#17", "#1.5"} <= numbers("2 apples on 17 January, 1.5 kg")
        )
        self.assertEqual(numbers("bike"), set())
        a, b, _ = weight([{"foo"}, {"bar"}, {"foo"}], {"foo", "bar"})
        self.assertGreater(b, a)


class Histories(unittest.TestCase):
    def test_late_is_a_revision(self):
        before, after = late()
        self.assertEqual(before["Patterns"], [(("a", "b"),), (("b", "c"),)])
        self.assertEqual(after["Patterns"], [(("a", "b"), ("a", "c"), ("b", "c"))])
        self.assertEqual(after["Prior"], before["Version"])
        self.assertLess(before["Recorded"], after["Recorded"])
        self.assertEqual(after["Reports"]["c"]["Lo"], before["Reports"]["c"]["Lo"])

    def test_count_empty_pattern_when_all_differ(self):
        p = patterns(
            [
                {"a": 1, "b": 2, "c": 3},
                {"a": 4, "b": 4, "c": 4},
                {"a": 1, "b": 1, "c": 1},
            ]
        )
        self.assertEqual(len(p), 2)
        self.assertEqual(p[0], ())
        self.assertEqual(len(p[1]), 3)
