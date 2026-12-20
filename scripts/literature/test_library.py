"""Offline checks for passage boundaries, citation selection and connection scope."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from embed import embed, passages
from library import Library, by_work


class LibraryChecks(unittest.TestCase):
    def test_page(self):
        words = [f"token{i}" for i in range(700)]
        chunks = list(passages(" ".join(words)))
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(0 < len(c) <= 1350 for c in chunks))
        self.assertTrue(set(words) <= {w for c in chunks for w in c.split()})
        self.assertEqual(list(passages("  ")), [])
        self.assertEqual(list(passages("fore-\ncast   time")), ["forecast time"])

    def test_titles(self):
        a = {"title": "Trip", "version": "v1", "score": 0.8}
        b = a | {"version": "v2"}
        c = a | {"title": "Time", "score": 0.9}
        self.assertEqual(by_work([a, b, c, a]), [c, b])
        self.assertEqual(by_work([b, a | {"score": 1}])[0]["version"], "v1")

    def test_profile(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "test.json"
            for url in [
                "http://example.org",
                "https://example.org/path",
                "https://example.org/?q=x",
            ]:
                f.write_text(json.dumps({"url": url}))
                with self.assertRaises(ValueError):
                    Library(f)

    def test_batch(self):
        with (
            patch.dict("os.environ", PAPER_EMBED_URL="https://example.org"),
            patch("urllib.request.urlopen") as fetch,
        ):
            stream = fetch.return_value.__enter__.return_value
            a, b = [1.0] * 1024, [2.0] * 1024
            stream.read.return_value = json.dumps(
                {"data": [{"index": 1, "embedding": b}, {"index": 0, "embedding": a}]}
            )
            self.assertEqual(embed(["one", "two"]), [a, b])
            with self.assertRaises(ValueError):
                embed(["one"])
            for bad in [[], [0.0] * 1024, [float("nan")] * 1024]:
                stream.read.return_value = json.dumps(
                    {"data": [{"index": 0, "embedding": bad}]}
                )
                with self.assertRaises(ValueError):
                    embed(["one"])
