import unittest
from types import SimpleNamespace

import numpy as np

from choices import read
from joint import collapse, pairs
from parent_rank import rank_topics
from prepare_parents import prepare


class Checks(unittest.TestCase):
    def test_ambiguous_names(self):
        reports = [
            {"id": "one", "text": "Éva has a bike"},
            {"id": "two", "text": "Jo sold a bike"},
        ]
        spans = {r["id"]: [[0, 14, 4, 7, "has", None, [10, 14], None]] for r in reports}
        self.assertEqual(
            prepare(reports, spans)["head/bike"], [["one", 10, 14], ["two", 10, 14]]
        )

    def test_unmatched(self):
        ids = [str(i) for i in range(30)]
        reader = SimpleNamespace(
            keys=ids,
            episode=dict(zip(ids, range(30))),
            orders={"walk": np.arange(30)[None, ::-1]},
        )
        result, links = rank_topics(
            reader, {}, reader.episode, 0, "she", {"actions": []}
        )
        self.assertFalse(links)
        for arm in result.values():
            np.testing.assert_array_equal(arm, reader.orders["walk"][0])

    def test_possible_together(self):
        a, b = ("A", 3, 0), ("B", 3, 0)
        separate, joint = pairs([{1: a, 2: b}, {1: b, 2: a}], 1, 2)
        self.assertEqual(collapse(separate), {(True, 0), (False, 0)})
        self.assertEqual(collapse(joint), {(False, 0)})
        self.assertEqual(len(joint), 2)

    def test_checkpoints(self):
        x, y = ("A", 3), ("B", 4)
        rows = [
            {"a": "a", "b": "b", "cut": 4, "joint": [(x, y), (x, x)]},
            {"a": "a", "b": "b", "cut": 8, "joint": [(x, y)]},
        ]
        self.assertEqual(read(rows, "a", "b", 4)["status"], "ambiguous")
        self.assertEqual(read(rows, "a", "b", 5)["status"], "not_evaluated")
        self.assertEqual(
            read(rows, "b", "a", 8)["relations"],
            [{"same_vehicle": False, "order": "after"}],
        )
        self.assertEqual(read(rows, "a", "b", 4)["status"], "ambiguous")
        self.assertIsNone(read(rows, "a", "b", 8)["decision"])
        rows[0]["joint"] = []
        self.assertEqual(read(rows, "a", "b", 4)["status"], "conflict")

    def test_limit_links_to_returned_sources(self):
        from parent_rank import page

        reader = SimpleNamespace(
            keys=["a", "b"],
            orders={"walk": np.array([[0, 1]])},
            fetch=lambda *a, **kw: {"rows": [{"episode": 1, "user": "a"}]},
        )
        support = {1: [["head/bike", "b", 0, 4]]}
        self.assertEqual(
            page(reader, "walk", 0, support, 0, 1)["rows"][0]["topic_candidates"], []
        )
        self.assertFalse(
            page(reader, "walk", 0, support, 0, 2)["rows"][0]["topic_candidates"][0][
                "direct"
            ]
        )
