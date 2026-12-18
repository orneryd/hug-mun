"""Offline checks for evidence isolation, gating and counterbalancing."""

import json
import tempfile
import unittest
from pathlib import Path

from axes_ingest import PREFIX, PROMPTS
from axes_sensitivity import SWAP, prompts
from axes_trial import excerpt, grid, hint, run_gate
from epoch_ingest import FIXTURES, classify, extract
from reader import MODELS


class Reply:
    def __init__(self, data):
        self.data = data

    def raise_for_status(self):
        return self

    def json(self):
        return self.data


class Fake:
    def __init__(self):
        self.sent = []

    def get(self, path):
        if path == "/slots":
            return Reply([])
        return Reply(
            {
                "model_path": MODELS["reader"][0],
                "model_alias": "fake",
                "build_info": MODELS["reader"][1],
            }
        )

    def post(self, path, json):
        self.sent.append(json)
        return Reply(
            {
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {"content": json["grammar"].split("[")[1][0]},
                    }
                ]
            }
        )


class AxesTest(unittest.TestCase):
    def test_same_text_separate_requests(self):
        c = Fake()
        data = extract("case", 1, FIXTURES[0])["data"]
        with tempfile.TemporaryDirectory() as temp:
            for _ in range(2):
                for letters, prompt in PROMPTS.values():
                    classify(
                        c, Path(temp), data, prompt=PREFIX + prompt, alphabet=letters
                    )
        self.assertEqual(len(c.sent), 3)
        self.assertEqual(len({p["messages"][0]["content"] for p in c.sent}), 3)
        for payload in c.sent:
            self.assertEqual(len(payload["messages"]), 2)
            self.assertEqual(json.loads(payload["messages"][1]["content"]), data)
            self.assertEqual(payload["temperature"], 0)

    def test_grid(self):
        cases = list(grid())
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp)
            run_gate(dest, cases)
            answers = json.loads((dest / "axes-lean.json").read_text())
        self.assertEqual(len(answers), 240)
        for x, (end, plan) in zip(cases, answers, strict=True):
            s = x["span"]
            same = x["identity"] == "S"
            correct = (s["scope"], s["role"]) in {("direct", "S"), ("handoff", "H")}
            admit = same and x["status"] == "A" and correct
            project = (
                same
                and x["status"] in ("A", "P")
                and s["scope"] == "schedule"
                and s["role"] == "S"
            )
            self.assertEqual(end, 514 if admit else None)
            self.assertEqual(plan, 514 if project else None)

    def test_recode(self):
        letters, changed = prompts()
        self.assertEqual(changed["reverse"].split("? ")[1][:3], "U =")
        self.assertIn("Prefer U over E", changed["recode"])
        for letter in letters:
            self.assertEqual(SWAP[SWAP[letter]], letter)

    def test_unconfirmed(self):
        r = extract("x", 1, FIXTURES[3])
        item = {
            "row": r,
            "codes": {"identity": "S", "status": "P", "timing": "H"},
            "prior": 1,
        }
        note = hint(item, [None, None])
        self.assertIn("start unverified", note)
        self.assertNotIn("inferred", note)
        self.assertEqual(excerpt("[Turn 1] A[Turn 2] B", 1), "A")
        self.assertEqual(excerpt("[Turn 1] A[Turn 1] B", 1), "")
