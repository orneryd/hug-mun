"""Deterministic controls for acquisition and conditional follow-ups."""

import unittest
from itertools import product

from timeline_axes import keywords

from acquire import build_index, candidates, frame, pack
from questions import minimum, remaining


def fixture():
    texts = {
        "u1": ["Pump repair was planned.", "No tests yet.", "Other noise."],
        "u2": ["Pump repair actually finished."],
        "u3": ["Pump repair was planned."],
        "u4": ["A separate report."],
    }
    bank = {k: [[0, len(t), t] for t in ts] for k, ts in texts.items()}
    cues = {k: [[] for _ in ts] for k, ts in texts.items()}
    obs = {k: [[] for _ in ts] for k, ts in texts.items()}
    cues["u2"][0] = [[0, 1, "finish"]]
    cues["u3"][0] = [[0, 1, "other"]]
    old = {
        "mode": "repeat",
        "rows": [["u1", n, 0, len(t)] for n, t in enumerate(texts["u1"])],
        "new": [],
    }
    return build_index(bank, cues), obs, old


class Tests(unittest.TestCase):
    def test_new_field_requires_link_and_different_passage(self):
        idx, obs, old = fixture()
        focus = keywords("pump")
        state = frame(idx, obs, old, focus)
        self.assertTrue({("u1", 0), ("u1", 1)} <= state[2])
        trace = {}
        free, edges = candidates(
            idx, obs, focus, [0, 1, 1, 1], state[4], state[5], trace
        )
        self.assertEqual(trace["pool"], {"u2", "u3", "u4"})
        self.assertIn(("u4", 0), free)
        self.assertEqual([e[1] for e in edges], [(("u1", 0), ("u2", 0))])
        self.assertEqual(edges[0][2], ("action", "revision"))
        page, size = pack(idx.bank, state, [edges[0][1][1]], old)
        self.assertLessEqual(size, 32000)
        self.assertEqual(page["rows"][:3], old["rows"])

    def test_empty_search_preserves_original(self):
        idx, obs, old = fixture()
        state = frame(idx, obs, old, set())
        self.assertIs(pack(idx.bank, state, [], old)[0], old)
        self.assertEqual(
            candidates(idx, obs, set(), [1] * 4, {}, set(idx.bank)), ([], [])
        )

    def test_conflict_is_not_support(self):
        with self.assertRaises(ValueError):
            remaining([], [], [])

    def test_same_source_and_independent_measurements(self):
        data = [
            {"first": a, "echo": a, "second": b} for a, b in product(range(2), repeat=2)
        ]
        answers = [(r["first"], r["second"]) for r in data]
        self.assertEqual(remaining(data, answers, ["first", "echo"]), [1, 1])
        self.assertEqual(
            minimum(data, answers, list(data[0])),
            [("first", "second"), ("echo", "second")],
        )
        with self.assertRaises(ValueError):
            minimum(data, answers, ["first", "echo"])

    def test_answer_need_not_identify_every_world(self):
        rows = [{"time": t} for t in (4, 5)]
        self.assertEqual(minimum(rows, [("before",), ("before",)], ["time"]), [()])
        self.assertEqual(remaining(rows, [("before",), ("before",)], []), [0])
