import unittest

import numpy as np

from episodes import alternatives
from glossary import Register, normalize, outer
from place_probe import role, sites
from rank_names import reorder, weights


def item(key, a, b, text):
    return {"Source": key, "Lo": a, "Hi": b, "Surface": text[a:b], "Label": "PERSON"}


class Cases(unittest.TestCase):
    def test_address(self):
        docs = {"a": "🚲 Mára went home.", "b": "mára answered", "c": "Marathon."}
        reg = Register(docs, [item("a", 2, 6, docs["a"])])
        self.assertEqual(reg.find("Does MÁRA know?"), [("mára", 5, 9)])
        self.assertEqual(reg.positions["mára"], {"a": [(2, 6)], "b": [(0, 4)]})
        self.assertEqual(reg.find("Mara"), [])
        with self.assertRaises(AssertionError):
            Register({"a": "Something else"}, [item("a", 2, 6, docs["a"])])
        for word in ("she", "it", "her", "the", "33", "."):
            self.assertIsNone(normalize(word))

    def test_nested(self):
        reg = Register(
            {"a": "old mill", "b": "mill", "c": "Old. Mill"}, [], ["Old Mill", "Mill"]
        )
        hits = reg.find("Old Mill and mill")
        self.assertEqual(len(hits), 3)
        self.assertEqual(outer(hits), [("old mill", 0, 8), ("mill", 13, 17)])
        self.assertEqual(list(reg.positions["old mill"]), ["a"])
        self.assertEqual(len(reg.positions["mill"]), 3)

    def test_independent(self):
        reg = Register({"a": "Q7", "b": "Q7N49", "c": "Q7"}, [])
        self.assertEqual(set(reg.positions["q7"]), {"a", "c"})
        self.assertEqual(reg.find("Q7M"), [])
        self.assertEqual(Register({"b": "Q7N49"}, []).find("Q7"), [])

    def test_direction(self):
        docs = {
            "a": "At York, headed to Dover.",
            "b": "I came from Dover.",
            "c": "Dover, yesterday.",
            "d": "At Dover then bound for York.",
            "e": "Walking towards York.",
        }
        reg = Register(docs, [], ["York", "Dover"])
        links = sites(reg, docs, ["york", "dover"], True)
        self.assertEqual(links, {"york": {"a"}, "dover": {"c", "d"}})
        self.assertEqual(len(reg.positions["dover"]), 4)
        self.assertEqual(role("out of Lake", 7), "origin")
        self.assertEqual(role("en route to J", 12), "goal")
        self.assertEqual(role("Today in York", 9), "possible_site")

    def test_order(self):
        walk = np.arange(156)
        groups = [0] * 125 + [1] * 31
        reg = Register({"a": "Xi"}, [], ["Xi"])
        w, d, n = weights(reg, reg.find("Xi"), {"a": 125}, groups)
        self.assertEqual(n, {126})
        self.assertEqual(w, {125: 1, 126: 0.5})
        direct, more = reorder(walk, w, d, n)
        self.assertIn(125, direct[:96])
        self.assertEqual(more[96:98].tolist(), [125, 126])
        self.assertTrue(np.array_equal(more[:96], walk[:96]))
        for arr in (direct, more, *alternatives(walk, np.array(groups))):
            self.assertTrue(np.array_equal(arr[:24], walk[:24]))
            self.assertEqual(sorted(arr), list(walk))
        for arr in reorder(walk, {}, set(), set()):
            self.assertTrue(np.array_equal(arr, walk))

    def test_disjoint(self):
        names = [("red fox", 0, 7), ("fox park", 4, 12)]
        self.assertEqual(outer(names), names)
