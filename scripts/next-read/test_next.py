"""Small, data-independent contract checks."""

import unittest

import numpy as np

from fill_positions import compare, usable
from follow_rank import schedule
from requests_follow import plan


class Next(unittest.TestCase):
    def test_request(self):
        text = "Did Mara repair bike 47?"
        parsed = [
            [0, 3, "do", "AUX", "aux", 2, ""],
            [4, 4, "Mara", "PROPN", "nsubj", 2, ""],
            [9, 6, "repair", "VERB", "ROOT", 2, ""],
            [16, 4, "bike", "NOUN", "dobj", 2, ""],
            [21, 2, "47", "NUM", "num", 3, ""],
        ]
        index = {"mara": {1}, "repair": {2}, "bike": {1, 2}, "47": {2}}
        p = plan(text, parsed, {1, 2}, index)
        self.assertEqual(p["query"], "Mara repair")
        self.assertEqual(p["checks"][p["focus"]][1:], [0, [1, 1]])
        self.assertTrue(
            any(part[2] == "47" for parts, _, _ in p["checks"] for part in parts)
        )
        index["repair"].add(1)
        self.assertIsNone(plan(text, parsed, {1, 2}, index)["query"])

    def test_scope(self):
        text = "Depot arrived"
        parsed = [
            [0, 5, "Depot", "PROPN", "nsubj", 1, ""],
            [6, 7, "arrive", "VERB", "ROOT", 1, ""],
        ]
        p = plan(text, parsed, {1}, {"depot": {1, 2}, "arrived": {2}})
        self.assertEqual(p["query"], text)
        self.assertEqual(p["checks"][p["focus"]][2], [1, 0])

    def test_page(self):
        walk = np.arange(100)
        docs = [set() for _ in walk]
        docs[98] = {"bike", "47"}
        docs[96] = {"bike"}
        order, chosen = schedule(
            walk, 72, [1, 2, *range(85, 100), 98], {"bike", "47"}, docs
        )
        self.assertEqual(chosen, [98, 96, 85, 86, 87, 88, 89, 90])
        self.assertEqual(list(order[:72]), list(walk[:72]))
        self.assertEqual(sorted(order), list(walk))
        self.assertEqual(set(order[:96]) - set(walk[:96]), {96, 98})
        unchanged, _ = schedule(walk, 72, [2, 6], {"bike"}, docs)
        self.assertTrue(np.array_equal(unchanged, walk))

    def test_partial(self):
        self.assertEqual(
            compare("Q7???", "Q7M42"), ([0, 1], [], [[2, "M"], [3, "4"], [4, "2"]])
        )
        same, bad, offers = compare("Q7M??", "Q7N49")
        self.assertEqual((same, bad, offers), ([0, 1], [2], [[3, "4"], [4, "9"]]))
        self.assertFalse(usable("overlap", True, same, bad, {True}))
        self.assertFalse(usable("overlap", True, [], [], {True}))

    def test_no_empty_or_disputed(self):
        for possible in (set(), {False}, {False, True}):
            self.assertFalse(usable("necessary", True, [0], [], possible))
        self.assertTrue(usable("necessary", False, [], [], {True}))
        self.assertTrue(usable("possible", False, [], [], {False, True}))
        with self.assertRaises(ValueError):
            usable("unknown", True, [], [], {True})
