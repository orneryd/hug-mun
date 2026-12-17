import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import api
import httpx
from answer import payload
from finish import digest
from judge import load
from prepare import documents, pack
from summary import stats


class Checks(unittest.TestCase):
    def test_api_budget_cache_and_capped_answers(self):
        with (
            tempfile.TemporaryDirectory() as d,
            patch.dict(os.environ, OPENAI_API_KEY="fake"),
        ):
            client = api.Client(Path(d))
            self.addCleanup(client.conn.close)
            self.addCleanup(client.http.close)
            body = payload(
                {
                    "evidence": "[Turn 1] No",
                    "question": "Why?",
                    "rubric": "ignored",
                    "answer": "ignored",
                    "category": "ignored",
                }
            )
            self.assertEqual(
                json.loads(body["input"]),
                {"evidence": "[Turn 1] No", "question": "Why?"},
            )
            with patch.object(client.http, "post") as post:
                post.return_value = httpx.Response(
                    200,
                    json={
                        "model": "gpt-6-luna",
                        "usage": {"input_tokens": 22, "output_tokens": 4},
                        "status": "incomplete",
                        "output": [
                            {
                                "type": "message",
                                "content": [{"type": "output_text", "text": "partial"}],
                            }
                        ],
                    },
                )
                self.assertEqual(client.complete("test-answer", body), "partial")
                self.assertEqual(client.complete("test-answer", body), "partial")
                with self.assertRaises(ValueError):
                    client.complete("test-answer", dict(body, input="other"))
                with patch.object(api, "CAP", 1), self.assertRaises(api.Budget):
                    client.complete("other", body)
                self.assertEqual(post.call_count, 1)
                self.assertEqual(
                    client.conn.execute("SELECT status,hash FROM calls").fetchone(),
                    ("incomplete", digest(body)),
                )

    def test_chronology(self):
        turns = [
            {"role": "user", "content": "new question"},
            {"role": "assistant", "content": "old suggestion"},
            {"role": "user", "content": "updated"},
        ]
        docs = documents(turns)
        self.assertEqual(set(docs), {"u1", "u3"})
        self.assertEqual(
            pack(docs, ["u3", "u1"]),
            "[Turn 1 ] User: new question\nAssistant: old suggestion\n[Turn 3 ] User: updated",
        )
        big = {str(i): (i, "", "a" * 2000, "b" * 800) for i in range(24)}
        self.assertLessEqual(len(pack(big, list(big))), 16000)

    def test_outcome(self):
        record = stats(
            [
                {"split": "a", "conversation": "1", "score": v, "answer_status": "ok"}
                for v in (0.0, 0.5, 1.0)
            ]
        )
        self.assertEqual(
            record,
            {
                "questions": 3,
                "capped": 0,
                "full_credit": 1,
                "percent": 50,
                "low": 50,
                "high": 50,
            },
        )

    def test_pin(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "src"
            p.mkdir()
            (p / "prompts.py").write_text("unexpected")
            with self.assertRaises(ValueError):
                load(Path(d))

    def test_complete_results(self):
        from summary import load as read_scores
        from summary import summarize

        root = Path(__file__).resolve().parents[2] / "notes/ai-generated/beam-full"
        path = root / "scores.csv"
        rows = read_scores(path)
        expected = json.loads((root / "summary.json").read_text())
        self.assertEqual(summarize(rows), expected)
        html = (root / "index.html").read_text().split("const study=", 1)[1]
        self.assertEqual(json.JSONDecoder().raw_decode(html)[0], expected)
        usage = json.loads((root / "usage.json").read_text())
        self.assertEqual(
            sum(m["requests"] for m in usage["models"].values()),
            len(rows) + sum(int(r["judge_calls"]) for r in rows),
        )
        self.assertLessEqual(
            sum(m["conservative_usd"] for m in usage["models"].values()), 15
        )
        with tempfile.TemporaryDirectory() as folder:
            bad = Path(folder) / "scores.csv"
            lines = path.read_text().splitlines()
            lines[1] = lines[2]
            bad.write_text("\n".join(lines))
            with self.assertRaises(KeyError):
                read_scores(bad)
