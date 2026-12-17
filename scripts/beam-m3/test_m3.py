import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
import numpy as np
import worker
from arms import cases, episodes, pack_events, segment, walk
from audit import diagnostic, packed
from embed_m3 import batches, check, fingerprint, texts, vectorize
from hybrid import pack_cases
from paired import comparison
from prepare import pack


class Tests(unittest.TestCase):
    def test_text_and_order(self):
        docs = {"a": (1, "", "x" * 2500, "b" * 300), "b": (3, "", "last", "")}
        strings = texts(docs, ["why?"])
        self.assertEqual(strings, ["x" * 2200 + " " + "b" * 240, "last", "why?"])
        self.assertNotEqual(
            fingerprint(docs, strings),
            fingerprint(dict(reversed(docs.items())), strings),
        )
        batch = list(batches(["x"] * 65 + ["y" * 16000, "z" * 800]))
        self.assertEqual([len(b) for b in batch], [64, 2, 1])
        with self.assertRaises(AssertionError):
            check(np.zeros((2, 1024)), 2)

    def test_retry_and_placement(self):
        def serve(req):
            x = json.loads(req.content)["input"]
            if len(x) > 2:
                return httpx.Response(413)
            data = [
                {"index": j, "embedding": np.eye(1, 1024, int(s))[0].tolist()}
                for j, s in enumerate(x)
            ]
            return httpx.Response(200, json={"model": "bge-m3", "data": data[::-1]})

        with (
            patch.dict("os.environ", BGE_URL="http://test.invalid/v1/embeddings"),
            httpx.Client(transport=httpx.MockTransport(serve)) as client,
        ):
            a = vectorize(client, ["3", "4", "7", "8"])
            self.assertEqual(a.argmax(axis=1).tolist(), [3, 4, 7, 8])

    def test_epochs_and_deduplication(self):
        keys = list("abcdefghijk")
        v = np.array([[1.0, 0.0]] * 9 + [[0.0, 1.0]] * 2)
        ranges, links = episodes(keys, v)
        self.assertEqual(ranges, [(0, 8), (8, 9), (9, 11)])
        self.assertEqual(walk(["b", "i", "k", "c"], links), ["b", "a", "i", "k"])
        self.assertEqual(walk(["b", "a", "i"], links), ["b", "a", "i"])
        self.assertEqual(walk(["k", "j"], links), ["k", "j"])
        with self.assertRaises(KeyError):
            walk(["absent"], links)

    def test_cues_and_coverage(self):
        docs = {
            f"u{i}": (i, "", "I plan to fix it. I fixed it. " + "x" * 900, "y" * 300)
            for i in range(1, 48, 2)
        }
        events = {k: segment(v) for k, v in docs.items()}
        self.assertEqual(
            [p[2] for p in events["u1"]["parts"]], ["plan", "done", "report"]
        )
        hits = list(reversed(docs))
        ev = pack_events(events, hits)
        self.assertLessEqual(len(ev), 16000)
        self.assertIn("[plan] I plan to fix it. [done] I fixed it.", ev)
        self.assertLess(ev.index("Turn 45 "), ev.index("Turn 47 "))
        item = {"ranks": hits, "evidence": ev}
        self.assertIn("u47", packed(item, docs))
        self.assertNotIn("u1", packed(item, docs))
        turns = [{"role": "user", "id": j} for j in (1, 2, 2, 3)]
        q = {"source_chat_ids": [[1, 3], 2]}
        self.assertEqual(
            diagnostic("event_ordering", q, turns, {"u1", "u2"}), ("ambiguous", 2, 1, 2)
        )
        q = {"source_chat_ids": {"updated_info": [3], "original_info": [1]}}
        self.assertEqual(
            diagnostic("knowledge_update", q, turns, {"u4"}), ("valid", 1, 1, 1)
        )

    def test_blind_arms(self):
        docs = {k: (i, "", str(i), "") for i, k in enumerate("abcd", 1)}
        events = {k: segment(v) for k, v in docs.items()}
        row = {
            "vector-24": ["a", "b"],
            "porter-hybrid-24": ["c", "b"],
            "porter-keyword-24": ["b", "a"],
        }
        result = cases(docs, events, dict.fromkeys(docs, "a"), [row], ["when"])
        self.assertEqual(result["dense"][0]["evidence"], pack(docs, ["a", "b"]))
        self.assertEqual(
            result["events"][0]["ranks"], pack_cases(docs, ["when"], [row])[0]["ranks"]
        )
        self.assertEqual(result["timeline"][0]["ranks"], ["c", "a"])
        self.assertTrue(
            all(set(v[0]) == {"question", "evidence", "ranks"} for v in result.values())
        )
        with self.assertRaises(AssertionError):
            pack_cases(docs, ["when"], [{**row, "vector-24": ["a", "a"]}])

    def test_pairing(self):
        keys = [("A", 1, "c", 1), ("A", 1, "c", 2), ("B", 1, "c", 1), ("B", 1, "c", 2)]
        self.assertEqual(
            comparison(keys, np.array([1.0, -1.0, 0.0, 0.5])),
            {
                "n": 4,
                "wins": 2,
                "losses": 1,
                "ties": 1,
                "delta_pp": 12.5,
                "low": 12.5,
                "high": 12.5,
            },
        )

    def test_scope_and_meter(self):
        with (
            tempfile.TemporaryDirectory() as d,
            patch.object(worker.api, "CAP", 0),
            patch.object(worker.answer, "run") as call,
        ):
            with self.assertRaises(ValueError):
                worker.run(Path(d), Path(d), "unplanned", "answer")
            call.assert_not_called()
            worker.run(Path(d), Path(d), "dense", "answer")
            call.assert_called_once_with(Path(d) / "dense", 12)
            self.assertEqual(worker.api.CAP, 9_500_000)

    def test_source_capacity_certificate(self):
        from depth import disjoint

        # Duplicate and missing IDs cannot certify extra distinct messages.
        self.assertEqual(disjoint([[["a", "b"]], [["b"]], [["c"], ["d"]], [[]]]), 2)
        self.assertEqual(disjoint([[[str(i)]] for i in range(25)]), 25)
