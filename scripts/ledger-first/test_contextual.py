"""Regression tests for causal context and paired model request boundaries."""

import json
import unittest
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx
from contextual import classify, lineages
from dual_graph import gate
from reader import MODELS


class HistoryTest(unittest.TestCase):
    def test_prefix(self):
        events = [
            (1, "a", "bike", True, False),
            (1, "b", "bike", True, False),
            (2, "c", "bike", False, True),
            (3, "d", "wheel", True, True),
            (4, "e", "bike", True, False),
            (5, "f", "bike", True, True),
            (6, "g", "bike", True, False),
            (7, "h", "bike", False, False),
            (7, "i", "", True, True),
            (8, "j", "bike", True, True),
        ]
        keys = {e[1] for e in events}
        all_rows = list(lineages(events, keys))
        for n in range(len(events) + 1):
            self.assertEqual(list(lineages(events[:n], keys)), all_rows[:n])
        self.assertEqual(all_rows[1][2], [])
        self.assertEqual(all_rows[4][2], [(1, "b")])
        self.assertEqual(all_rows[7][2], [(4, "e"), (5, "f"), (6, "g")])
        self.assertEqual(all_rows[8][2], [])
        self.assertEqual(all_rows[9][2], all_rows[7][2])
        with self.assertRaises(ValueError):
            list(lineages(events[::-1], keys))

    def test_compiled(self):
        base = {"scope": "a", "topic": "bike", "happened": True, "turn": 6, "id": "now"}
        requests = []
        expected = []
        for flags in product([False, True], repeat=6):
            raw = [
                {**base, "turn": t, "id": str(t), "happened": f}
                for t, f in enumerate(flags)
            ]
            noise = [
                {**base, "turn": 5, **d}
                for d in [
                    {"turn": 7},
                    {"scope": "b"},
                    {"topic": "wheel"},
                    {"id": ""},
                    {"happened": False},
                ]
            ]
            requests.append({"anchor": base, "candidates": [base, *noise, *raw[::-1]]})
            expected.append([str(i) for i, f in enumerate(flags) if f][-3:])
        for attr in ("scope", "topic"):
            requests.append({"anchor": {**base, attr: ""}, "candidates": raw[::-1]})
            expected.append([])
        with gate("context") as pick:
            self.assertEqual(pick(requests), expected)

    def test_requests(self):
        case = {
            "id": "test",
            "current": ["I tried", "it failed"],
            "earlier": [{"quote": "Yesterday it worked"}],
        }
        sent = []

        def fake(request):
            if request.url.path == "/props":
                name, build = MODELS["reader"]
                return httpx.Response(
                    200,
                    json={
                        "model_path": name,
                        "build_info": build,
                        "model_alias": "test",
                    },
                )
            if request.url.path == "/slots":
                return httpx.Response(200, json=[{"is_processing": False}])
            self.assertEqual(request.url.path, "/v1/chat/completions")
            payload = json.loads(request.content)
            self.assertEqual(payload["temperature"], 0)
            sent.append(json.loads(payload["messages"][1]["content"]))
            return httpx.Response(
                200,
                json={
                    "choices": [{"message": {"content": "F"}, "finish_reason": "stop"}],
                    "usage": {},
                },
            )

        with (
            TemporaryDirectory() as folder,
            httpx.Client(
                base_url="http://localhost", transport=httpx.MockTransport(fake)
            ) as cli,
        ):
            for i in range(2):
                pair = {**case, "id": str(i)}
                self.assertEqual(
                    classify(cli, Path(folder), pair, i), {"alone": "F", "context": "F"}
                )
                classify(cli, Path(folder), pair, i)
            classify(cli, Path(folder), {**case, "earlier": []}, 2)
        self.assertEqual(
            [bool(r["earlier_reports"]) for r in sent],
            [False, True, True, False, False],
        )
        self.assertTrue(all(r["current_pair"] == case["current"] for r in sent))

    def test_anchor_and_quote(self):
        from unittest.mock import patch

        from contextual import reconstruct
        from reader import digest

        a = {
            "scope": "demo",
            "turn": 2,
            "seq": 3,
            "start": 0,
            "id": "x",
            "text": "I tried",
        }
        b = {**a, "seq": 4, "start": 8, "id": "y", "text": "to fix the bike"}
        pair = {"a": a, "b": b, "id": digest(["demo", "x", "y"])}
        spans = {
            "x": {"Turn": 2, "Offset": 0, "Quote": "I tried", "Next": "y"},
            "y": {"Turn": 2, "Offset": 8, "Quote": "to fix the bike"},
            "earlier": {"Turn": 1, "Quote": "ø" * 410},
        }
        for topic, anchor, depth in [("", "y", 1), ("bike", "x", 1), ("wheel", "x", 0)]:
            events = [
                (1, "earlier", "bike", True, True),
                (2, "x", topic, True, True),
                (2, "y", "bike", True, True),
                (3, "future", "bike", True, True),
            ]
            with (
                patch("contextual.adjacent", return_value=spans),
                patch("contextual.history", return_value=events),
            ):
                (row,) = reconstruct("demo", [pair], None, None)
            self.assertEqual(row["anchor"], anchor)
            self.assertEqual(len(row["earlier"]), depth)
            if depth:
                self.assertEqual(
                    row["earlier"], [{"id": "earlier", "turn": 1, "quote": "ø" * 360}]
                )
