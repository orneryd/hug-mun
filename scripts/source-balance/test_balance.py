"""Invariants of the exploratory layouts, source counting and measurements."""

import unittest
from inspect import signature

from local_reader import local

from broad import SYNTHESIS, unique
from corroboration import origins, trial
from exchange_pack import around, plan, unpack
from keep_user import ORDER
from read_scores import metrics


class Balance(unittest.TestCase):
    def test_route(self):
        self.assertTrue(SYNTHESIS.search("Summarise the chain repairs."))
        self.assertFalse(SYNTHESIS.search("How much did my chain cost?"))
        self.assertTrue(ORDER.search("Give an overview in chronological order."))
        self.assertEqual(unique(["p", "q"], ["q", "r"]), ["p", "q", "r"])

    def test_anchor(self):
        text = "x" * 800
        self.assertEqual(around(text, (0, 144), 360), (0, 360))
        self.assertEqual(around(text, (656, 800), 360), (440, 800))
        self.assertEqual(around("x", (0, 1), 160), (0, 1))

    def test_roundtrip(self):
        docs = {
            "u1": (1, "", "My bike\nchain", "It cost $10."),
            "u3": (3, "", "Which bike?", "The old one."),
        }
        order = {k: ["u3", "u1"] for k in ("old", "hybrid", "flat", "guided")}
        layouts = plan(docs, "When did I buy it?", order, 500, {(1, 2), (3, 4)})
        for slots in layouts.values():
            view, _, bill = unpack(docs, slots, 500)
            self.assertEqual(list(view), ["u1", "a2", "u3", "a4"])
            self.assertEqual(view["u1"][0][2], "My bike\nchain")
            with self.assertRaises(AssertionError):
                unpack(docs, slots, bill - 1)
            with self.assertRaises(AssertionError):
                unpack(docs, slots * 2, 500)
        with self.assertRaises(AssertionError):
            plan(docs, "What?", order, 500, {(1, 2)})

    def test_same_words(self):
        self.assertEqual(
            origins([(1, 0, "blue"), (1, 0, "blue"), (2, 0, "blue")]),
            ((0, "blue"), (0, "blue")),
        )
        with self.assertRaises(ValueError):
            origins([(1, 0, "blue"), (1, 0, "green")])

    def test_one_item(self):
        rows = trial([(("v1", 5),), (("v2", 6),)], ["first", "second"], ["r01"], 100)
        result = {(r["case"], r["method"]): r for r in rows}
        self.assertEqual(result["one", "copies_vote"]["wrong"], 2)
        self.assertEqual(result["one", "distinct"]["open"], 2)
        self.assertEqual(result["one", "twice"]["open"], 2)
        self.assertEqual(result["one", "disputed"]["right"], 2)
        self.assertEqual(result["two_same", "disputed"]["wrong"], 2)

    def test_excerpts(self):
        r = metrics(
            {"wheel", "chain"},
            {"photo"},
            {"chain", "wheel", "extra"},
            {"chain", "bike"},
        )
        self.assertEqual((r["shared"], r["recovery"], r["rotated"]), (0.5, 1, 0))
        self.assertEqual(r["unseen"], 2)
        self.assertEqual(metrics({"x"}, {"y"}, set(), {"x"})["precision"], 0)
        self.assertEqual(signature(local).parameters["context"].default, 4096)


if __name__ == "__main__":
    unittest.main()
