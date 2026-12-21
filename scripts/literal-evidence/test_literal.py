import unittest

from event_year import alternatives, consensus
from sequence_score import ordered

from answers import choose, gaps
from literal_scores import hit
from lookup import dates, pairs, unique_turn


class Literal(unittest.TestCase):
    def test_labels(self):
        options = [["u1", 0], ["u3", 1]]
        self.assertEqual(choose(options, "source", "B A"), options[::-1])
        for letters in ("U", "H B", "A A"):
            self.assertFalse(choose(options, "source", letters))

    def test_distinct(self):
        two = [("u1", 1), ("u1", 2)]
        self.assertFalse(hit(two, [{1}, {1}]))
        self.assertFalse(pairs([two, two]))
        self.assertEqual(unique_turn(two), two[:1])

    def test_orientation(self):
        items = [("u1", 0), ("u3", 1)]
        self.assertTrue(hit(items, [{3}, {1}]))
        self.assertFalse(hit(items, [{3}, {1}], True))
        self.assertEqual(len(pairs([items, items])), 1)
        self.assertEqual(choose({"lanes": [items, items]}, "split"), items)

    def test_calendar(self):
        self.assertEqual(dates("On February 29, 2024."), ((2024, 2, 29),))
        self.assertFalse(dates("On February 29, 2023."))
        self.assertEqual(len(alternatives([0, 2, 28], [0, 3, 1])), 2)
        self.assertIsNone(consensus([1, 2]))

    def test_gap(self):
        histories = [{1: ("car", 1), 2: ("car", b)} for b in (2, 3)]
        self.assertEqual(gaps(histories, 1, 2), [1, 2])
        self.assertEqual(gaps(histories[:1], 1, 2), [1])
        with self.assertRaises(AssertionError):
            gaps([], 1, 2)

    def test_order(self):
        self.assertEqual(ordered([{1}, {1}, {3}]), 2)
        self.assertEqual(ordered([{2}, {1}]), 1)
        self.assertEqual(ordered([{1, 3}, {2}, {3}]), 3)
