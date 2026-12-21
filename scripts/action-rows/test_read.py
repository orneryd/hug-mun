import unittest

import numpy as np

from project_rows import project
from select_rows import bounds, candidates, pick, ties, vote


class TestCompact(unittest.TestCase):
    def test_subject_and_fallback(self):
        text = "Éva fixed it."
        frame = [0, 12, 4, 9, "fix", [0, 3], [10, 12], []]
        row = project(text, ["u1", 4, 12, 0], [frame], "a2", ["u7"])
        self.assertIsNone(row["value"])
        self.assertEqual(row["quote"], "fixed it")
        self.assertFalse(row["subject"]["in_quote"])
        self.assertTrue(row["object"]["in_quote"])
        self.assertEqual(row["disputes"], ["u7"])
        self.assertEqual(row["review"], "check_dispute")
        fallback = project("White van.", ["u3", 0, 10, None], [], None, [])
        self.assertEqual(fallback["kind"], "unbound")
        self.assertIsNone(fallback["value"])
        for item in (["u1", 0, 3, 0], ["u1", 0, 12, -1], ["u1", 0, 15, None]):
            with self.assertRaises(ValueError):
                project(text, item, [frame], None, [])

    def test_clipping(self):
        text = "a" * 600
        for i in [0, 200, 590]:
            for c in (True, False):
                a, b = bounds(text, [0, len(text), i, i + 10], c)
                self.assertTrue(0 <= a <= i < i + 10 <= b <= len(text))
                self.assertEqual(b - a, 240)

    def test_vote_ties(self):
        v = ties(np.array([0, 2, 3, 2]))
        np.testing.assert_allclose(v, [0, 1 / 62.5, 1 / 61, 1 / 62.5])
        np.testing.assert_allclose(vote([2, 0], 3), [1 / 62, 0, 1 / 61])

    def test_search_no_verb_and_competing_actions(self):
        docs = {"u1": "He left. She ran.", "u3": "Near town."}
        spans = {
            "u1": [
                [0, 7, 3, 7, "leave", [0, 2], [], []],
                [9, 16, 13, 16, "run", [9, 12], [], []],
            ],
            "u3": [],
        }
        terms = {"run"}
        bank = {k: candidates(t, spans[k], terms) for k, t in docs.items()}
        rows = pick(list(docs), docs, spans, bank, terms, np.array([0.1, 0.1]), [], [])
        self.assertEqual(rows["clause"], [["u1", 9, 16, 1], ["u3", 0, 10, None]])
        self.assertEqual(rows["action"][0], ["u1", 0, 17, 1])
