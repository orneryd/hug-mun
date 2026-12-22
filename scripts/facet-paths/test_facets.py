import unittest

from facets import Postings, features, graph
from panel import QUERY, trial


class TestFacets(unittest.TestCase):
    def test_split(self):
        for link in ("timeline", "pair"):
            q = trial("The bike was fixed.", "It was Friday.", link)
            self.assertEqual(q["intersect"], ["candidate"])
            self.assertFalse(q["local"])
            self.assertEqual(bool(q["exchange_only"]), link == "pair")
            self.assertEqual(
                q, trial("The bike was fixed.", "It was Friday.", link, True)
            )

    def test_disconnected(self):
        q = trial("The bike was fixed.", "It was Friday.", None)
        self.assertFalse(q["intersect"])
        self.assertTrue(q["union"])

    def test_separate_segments(self):
        self.assertFalse(trial("Mara left. A bike arrived.", "", None)["intersect"])

    def test_repeat(self):
        self.assertFalse(trial("Bike bike bike", "Bike", "timeline")["intersect"])

    def test_absent(self):
        self.assertFalse(
            trial("Returned", "Mara Friday bike Salem", "pair")["intersect"]
        )

    def test_direct(self):
        self.assertEqual(
            trial("Mara returned the bike", "", None)["local"], ["candidate"]
        )

    def test_timeline(self):
        docs = {"a": "bike", "b": "neutral", "c": "Friday"}
        edges = graph(set(docs), [], [{"ids": list(docs)}])
        idx = Postings(docs, [QUERY])
        q, _, _ = idx.query(QUERY, {"b", "c"}, {"a"}, edges, {"a": 1}, {})
        self.assertFalse(q["intersect"])

    def test_unseen(self):
        docs = {"a": "bike", "b": "Friday"}
        edges = graph(set(docs), [("a", "b")], [])
        idx = Postings(docs, [QUERY])
        q, _, _ = idx.query(QUERY, set(), set(docs), edges, {"a": 1, "b": 2}, {})
        self.assertFalse(q["intersect"])
        self.assertEqual(q["union"], ["b", "a"])

    def test_scope(self):
        with self.assertRaises(ValueError):
            graph({"a"}, [("a", "b")], [])
        with self.assertRaises(ValueError):
            graph({"a"}, [], [{"ids": ["a", "a"]}])
        with self.assertRaises(ValueError):
            graph({"a"}, [], [{"ids": ["z"]}])

    def test_pronoun(self):
        self.assertEqual(features("she", {"she": "person"}), ({}, set()))

    def test_different_event(self):
        # A lexical collision is a false lead. No event ID is assigned.
        self.assertEqual(
            trial("Jo parked a van in Salem on Friday.", "", None)["intersect"],
            ["candidate"],
        )
