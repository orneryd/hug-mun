"""Synthetic contract checks. No retrieval calls or model needed."""

import json
import unittest

from database import materialize
from evaluate import numeric, targets
from point import plan
from run import request
from score import exact, hit, paired


class Study(unittest.TestCase):
    def test_controls(self):
        hits = [("A", 12, "First in rank"), ("B", 2, "Earlier")]

        def content(timed):
            return json.loads(
                json.loads(request("question", hits, timed))["messages"][1]["content"]
            )

        self.assertEqual(
            content(False)["reports"],
            [
                {"tag": "A", "report": "First in rank"},
                {"tag": "B", "report": "Earlier"},
            ],
        )
        self.assertEqual(
            content(True)["reports"],
            [
                {"tag": "B", "report": "Earlier", "turn": 2},
                {"tag": "A", "report": "First in rank", "turn": 12},
            ],
        )

    def test_targets(self):
        label = {"source_chat_ids": {"original_info": [1], "updated_info": [2]}}
        turns = [{"id": 1, "role": "user"}, {"id": 2, "role": "user"}]
        hits = [("A", 2, "")]
        self.assertEqual(targets(label, turns, hits), ("valid", "A", 0))
        self.assertEqual(targets(label, turns, []), ("valid", "", 0))
        self.assertEqual(targets(label, turns + turns, hits)[0], "ambiguous")
        self.assertEqual(targets({}, turns, hits)[0], "unlabeled")
        self.assertEqual(targets(label, turns[:1], hits)[0], "missing")
        turns[1]["role"] = "assistant"
        self.assertEqual(targets(label, turns, hits)[0], "nonuser")

    def test_numeric(self):
        self.assertEqual(numeric("15,000 and 1.0 and 1"), {1, 15000})
        self.assertEqual(numeric("3, 130"), {3, 130})
        self.assertFalse(exact({"numeric": "0"}, "rank"))
        self.assertFalse(exact({"numeric": "1", "rank_status": "length"}, "rank"))

    def test_paired(self):
        vals = [
            {"case": "500K-01-1", "updated": "A", "rank": "?", "time": "A"},
            {"case": "500K-01-2", "updated": "A", "rank": "A", "time": "B"},
        ]
        a = paired(vals, lambda r: hit(r, "rank"), lambda r: hit(r, "time"))
        self.assertEqual(
            a,
            {"pp": 0.0, "low": 0.0, "high": 0.0, "clusters": 1, "gained": 1, "lost": 1},
        )

    def test_store(self):
        text, n, m = materialize(
            [
                {
                    "case": "1M-02-1",
                    "positions": "12 3",
                    "chronological": "BA",
                    "cues": "B",
                }
            ]
        )
        self.assertEqual((n, m), (2, 1))
        self.assertIn("ends:12", text)
        self.assertIn('["1M-02-1-cue","B"]', text)
        statement = plan(
            {"1M-01-1": [("A", 3, ""), ("B", 1, ""), ("C", 5, ""), ("D", 10, "")]}
        )
        self.assertIn('["1M-01-1","C"]', statement)
        self.assertNotIn("begins:10", statement)
