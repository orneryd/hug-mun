"""Offline protocol tests. No API credentials needed."""

import json
import tempfile
import unittest
from pathlib import Path

from luna_score import durations
from luna_trial import SYSTEM, next_rows, trial


class Reader(unittest.TestCase):
    def test_duration(self):
        self.assertEqual(
            durations("**two** weeks (14 days)"), {("2", "week"), ("14", "day")}
        )
        self.assertEqual(durations("October 2024"), set())

    def test_follow(self):
        rows = {
            "u1": ["u1", "user", None, "bike"],
            "a2": ["a2", "assistant", None, "maybe"],
            "u3": ["u3", "user", None, "chain"],
            "a4": ["a4", "assistant", None, "okay"],
        }
        self.assertEqual(next_rows(rows, {"u1"}, "chain"), ["u3", "a4"])
        self.assertEqual(next_rows(rows, {"u1"}, "absent"), [])

        class Client:
            def __init__(self):
                self.requests = []

            def complete(self, name, body):
                self.requests.append(json.loads(json.dumps(body)))
                return ["READ chain", "READ u3", "The chain [u3]."][
                    len(self.requests) - 1
                ]

        client = Client()
        with tempfile.TemporaryDirectory() as path:
            trial(
                client,
                Path(path),
                "demo",
                0,
                {"question": "What?", "sources": [{"id": "u1"}]},
                rows,
            )
            log = json.loads((Path(path) / "demo-00.json").read_text())
        self.assertEqual(len(log), 3)
        self.assertEqual(log[0]["opened"], ["u3", "a4"])
        self.assertEqual(log[1]["opened"], list(rows))
        self.assertEqual(client.requests[0]["instructions"], SYSTEM)
        last = client.requests[-1]["input"]
        self.assertEqual(
            [m["role"] for m in last],
            ["user", "assistant", "user", "assistant", "user"],
        )
        self.assertIn("No more reads", last[-1]["content"])
        self.assertIn("chain", last[-1]["content"])
