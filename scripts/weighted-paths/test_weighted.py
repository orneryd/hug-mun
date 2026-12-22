import unittest

from facets import Postings, features, graph
from weighting import exposed, points, ranked_paths, veto


class WeightedTests(unittest.TestCase):
    def test_bonus(self):
        self.assertEqual([points(8, i) for i in range(1, 5)], [6, 7, 8, 8])
        self.assertEqual(points(8, 4, False), 6)
        self.assertGreater(points(16, 1), points(8, 2))
        self.assertGreater(points(32, 1), points(8, 4))

    def test_invalid(self):
        for args in ((0, 1), (1, 0), (1, 5)):
            with self.assertRaises(ValueError):
                points(*args)

    def test_rare(self):
        q = features(
            "Mara bike Friday", {"mara": "person", "bike": "object", "friday": "date"}
        )
        docs = {
            "u": "Mara",
            "v": "Bike on Friday",
            **{str(i): "Bike Friday" for i in range(10)},
        }
        for source in (docs, dict(reversed(list(docs.items())))):
            idx = Postings(source, [q])
            queues, _, _, _ = ranked_paths(
                idx, q, set(), {"u", "v"}, {}, {"u": 1, "v": 999}, {}
            )
            self.assertEqual(queues["union"], ["v", "u"])
            self.assertEqual(queues["weighted"], ["u", "v"])

    def test_link(self):
        q = features("bike Friday", {"bike": "object", "friday": "date"})
        docs = {"a": "bike", "b": "bike", "x": "Friday"}
        edges = graph(set(docs), [], [{"ids": ["b", "x"]}])
        queues, _, _, _ = ranked_paths(
            Postings(docs, [q]), q, {"x"}, {"a", "b"}, edges, {"a": 9, "b": 1}, {}
        )
        self.assertEqual(queues["weighted"], ["b", "a"])
        self.assertEqual(queues["local"], ["a", "b"])

    def test_preserve(self):
        q = features("Collected bicycles", {"bicycle": "object"})
        idx = Postings(
            {"a": "collected", "b": "Bicycle", "c": "fixed", "d": "bicycles"}, [q]
        )
        self.assertEqual(exposed(idx, q, {"a", "b", "c"}), {"a", "b"})

    def test_overlap_overrides_votes(self):
        self.assertEqual(
            veto("guarded", "n", {"old"}, {"old"}, {"n": 999, "old": 1}), "overlap"
        )

    def test_combined(self):
        for n in [5, 6, 7]:
            self.assertEqual(
                veto("guarded", "n", {"a", "b"}, set(), {"n": n, "a": 2, "b": 4}),
                "" if n == 7 else "votes",
            )

    def test_strict(self):
        self.assertEqual(veto("strict", "n", {"a"}, set(), {}), "absolute")
        self.assertEqual(veto("strict", "n", set(), set(), {}), "")

    def test_unknown(self):
        self.assertEqual(veto("guarded", None, {"a"}, set(), {}), "votes")

    def test_counterexample(self):
        # An elliptical but relevant message might contain no query term.
        q = features("When did Mara return?", {"mara": "person"})
        idx = Postings({"a": "Yesterday.", "b": "Mara ordered lunch."}, [q])
        self.assertEqual(
            veto("guarded", "b", {"a"}, exposed(idx, q, {"a"}), {"b": 2, "a": 1}), ""
        )

    def test_plain(self):
        self.assertEqual(veto("weighted", "n", {"a"}, {"a"}, {}), "")
