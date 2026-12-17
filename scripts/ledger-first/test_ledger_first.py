"""Local fixtures. No live server, network credentials or benchmark labels."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import httpx
from client import query
from query_trial import variants
from reader import MODELS, call, pack
from run_store import observed, render
from windows import excerpt


class LedgerTests(unittest.TestCase):
    def test_observation_source(self):
        raw = {
            "src": 41,
            "key": "41.4",
            "start": 4,
            "stop": 17,
            "detail": "Bike cost $32",
        }
        a = observed("asset", raw, "xyz Bike cost $32 elsewhere")
        self.assertEqual(a["numbers"], "32")
        self.assertEqual(json.loads(a["key"]), ["asset", "41.4"])
        self.assertNotIn("detail", a)
        with self.assertRaises(AssertionError):
            observed("asset", raw, "xyz Bike cost $89 elsewhere")
        self.assertEqual(excerpt("123456", 1), "123456")
        self.assertEqual(excerpt("q" * 400, 150), "q" * 128)

    def test_max_size(self):
        records = [[i, "q" * 240] for i in range(200)]
        self.assertLessEqual(len(pack(records)), 16000)
        decoded = [json.loads(s) for s in pack(records).splitlines()[1:]]
        self.assertEqual(decoded, records[: len(decoded)])
        self.assertGreater(len(decoded), 0)
        self.assertEqual(render([]), "")

    def test_query_terms(self):
        def token(text, pos, stop=False, tag=""):
            return SimpleNamespace(
                text=text,
                lemma_=text.lower(),
                pos_=pos,
                is_alpha=text.isalpha(),
                is_stop=stop,
                ent_type_=tag,
            )

        doc = [
            token("I", "PRON", True),
            token("ONLY", "ADV", True),
            token("car", "NOUN"),
            token("A79", "PROPN"),
            token("2024", "NUM", tag="DATE"),
            token("2", "NUM"),
        ]
        synonyms = {("NOUN", "car"): "auto"}
        raw = variants(doc, synonyms)
        self.assertEqual(raw["control"], "car")
        self.assertEqual(raw["names"], "car i only a79")
        strict = variants(doc, synonyms, {"auto"})
        self.assertEqual(strict["dates"], "car 2024")
        self.assertEqual(strict["names"], "car a79")
        self.assertEqual(strict["numbers"], "car a79 2024")
        self.assertEqual(strict["combined"], "car a79 2024 auto")
        for corpus in [set(), {"car", "auto"}]:
            self.assertEqual(variants(doc, synonyms, corpus)["expand"], "car")

    def test_control(self):
        self.assertEqual(query("timeline").replace(",{limit:160}", ""), query("stable"))
        self.assertNotIn("scope:", query("timeline").split("YIELD")[0])
        self.assertIn("node.scope=$scope", query("timeline"))

    def test_mock_identity(self):
        events = []

        def respond(request):
            path = request.url.path
            events.append(path)
            if path == "/props":
                name, build = MODELS["judge"]
                return httpx.Response(
                    200,
                    json={
                        "model_path": name,
                        "build_info": build,
                        "model_alias": "gemma",
                    },
                )
            if path == "/slots":
                return httpx.Response(200, json=[{"is_processing": False}])
            self.assertEqual(path, "/v1/chat/completions")
            return httpx.Response(
                200,
                json={
                    "choices": [
                        {"message": {"content": "0.5"}, "finish_reason": "stop"}
                    ],
                    "usage": {},
                },
            )

        with (
            TemporaryDirectory() as folder,
            httpx.Client(
                transport=httpx.MockTransport(respond), base_url="http://127.0.0.1"
            ) as c,
        ):
            path = Path(folder) / "case.json"
            call(c, "judge", path, "grade", {})
            call(c, "judge", path, "grade", {})
            self.assertEqual(json.loads(path.read_text())["credit"], 0.5)
            self.assertEqual(events.count("/v1/chat/completions"), 1)
            with self.assertRaises(AssertionError):
                call(c, "reader", path, "grade", {})
            with self.assertRaises(AssertionError):
                call(c, "judge", path, "grade", {"question": "different"})


if __name__ == "__main__":
    unittest.main()
