import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from field_view import FieldReader
from grade_chain import depth, quantile
from reports import lookup
from search_chain import incidence, permute, propagate, transition, vocabulary


class ChainTest(unittest.TestCase):
    def test_transition(self):
        single = incidence([[0, 1], [1, 2]], 4)
        first = np.eye(4)
        actual = transition(single)(first)
        np.testing.assert_allclose(actual[:, 1], [0.25, 0.5, 0.25, 0])
        np.testing.assert_allclose(actual[:, 3], [0, 0, 0, 1])
        np.testing.assert_allclose(actual.sum(axis=0), np.ones(4))
        empty = incidence([], 4)
        np.testing.assert_allclose(propagate(first, empty, empty, empty), first)

    def test_question_words_are_not_graph_edges(self):
        a, b, c = vocabulary(
            ["car repair", "van"], ["turn left", "repair"], ["repair", "notfound"]
        )
        np.testing.assert_array_equal(
            a[:, 0] + b[:, 0], 0
        )  # The only shared term is ubiquitous.
        np.testing.assert_array_equal(a[:, 1], 0)
        np.testing.assert_array_equal(b[:, 1], 0)
        self.assertEqual(c.shape, (2, 1))
        _, _, d = vocabulary(
            ["car repair", "van"], ["turn left", "repair"], ["van", "van", "van"]
        )
        np.testing.assert_array_equal(c.toarray(), d.toarray())

    def test_refill_and_depth(self):
        self.assertEqual(permute([1, 3], [0, 1, 2, 3]).tolist(), [1, 3, 0, 2])
        self.assertEqual(quantile(range(1, 100)), 95)
        self.assertEqual(depth(25, 0.96), 24)
        self.assertEqual(depth(25, 0.97), 25)

    def test_hidden_identifier(self):
        data = [{"id": "r01", "text": "sedan"}, {"id": "r02", "text": "van"}]
        options = lookup({"text": "r02 sedan"}, data)
        self.assertEqual(options["explicit"], ["r02"])
        self.assertEqual(options["direct"], ["r01"])
        self.assertEqual(lookup({"text": "r02"}, data)["walk"], [])

    def test_pages(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            np.savez(
                root / "demo.npz",
                ids=["u1", "u3", "u5"],
                replies=["a2", "a4", ""],
                walk=np.tile([2, 0, 1], (20, 1)),
            )
            edges = [["u5", "u1", "fee"]]
            (root / "demo.json").write_text(
                json.dumps(
                    {
                        "episodes": [["u1", "u3"], ["u5"]],
                        "dates": ["2020-02-02"],
                        "claims": [["u3"]],
                        "challenges": edges,
                    }
                )
            )
            reader = FieldReader(
                root,
                {
                    "scope": "demo",
                    "disputes": edges,
                    "values": [
                        ["u5", 0, 5, "calendar", "?-5-9", [], True, [], 0, 5, "May 9"]
                    ],
                },
            )
            a = reader.fetch(0, count=1)
            x = a["rows"][0]
            self.assertEqual(x["challenges"], [["u1", "fee"]])
            self.assertEqual(x["reported_order"], 3)
            self.assertIsNone(x["reply"])
            self.assertEqual(x["possible_dates"], [])
            self.assertTrue(x["observations"][0]["missing_year"])
            x["observations"][0]["quote"] = "bad"
            x["challenges"][0][0] = "bad"
            y = reader.fetch(0)["rows"][0]
            self.assertEqual(y["observations"][0]["quote"], "May 9")
            self.assertEqual(y["challenges"][0][0], "u1")
            b = reader.fetch(0, a["next_offset"])
            self.assertEqual([r["user"] for r in b["rows"]], ["u1", "u3"])
            self.assertEqual(b["rows"][1]["possible_dates"], ["2020-02-02"])
            self.assertIsNone(b["next_offset"])
            self.assertIsNone(b["decision"])
            for ix, offset in ((-1, 0), (0, -1), (20, 0), (1, 4)):
                with self.assertRaises(ValueError):
                    reader.fetch(ix, offset)
