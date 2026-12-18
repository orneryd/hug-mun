"""Use the same embedded database and parameterized templates as the study."""

import os
import unittest
from pathlib import Path

from client import DB
from lifecycle_roles import prepare
from reader import digest
from subject_index import Index, alias, rewrite


class TestActor(unittest.TestCase):
    def test_guard(self):
        for word in (
            "he",
            "He",
            "she",
            "SHE",
            "they",
            "it",
            "I",
            "we",
            "her",
            "him",
            "she ",
            "' OR TRUE",
        ):
            self.assertFalse(alias(word))
        p = {"name": "mara", "id": digest("p")}
        for s in (
            "She never paid.",
            "She didn't pay.",
            "She planned to pay.",
            "She will pay.",
        ):
            self.assertIsNone(rewrite(prepare([], s), p))

    def test_scoped_query(self):
        lab = Path(os.environ["SUBJECT_LAB"])
        with DB(lab / "ledgerprobe", lab / "test.log") as db:
            idx = Index(db)
            info = prepare([(1, "I met Mara.")], "She paid for the repair on July 6.")
            info.update(turn=2, source=digest("payment"))
            idx.ingest("trip", info, "A")
            uid, pred = idx.compile("trip", "When did Mara pay for the repair?")
            self.assertTrue(uid)
            self.assertEqual(pred, "pay")
            self.assertEqual(
                idx.trace[-1]["reading"]["text"], "Mara paid for the repair on July 6."
            )
            self.assertEqual(info["raw"], "She paid for the repair on July 6.")
            result = [[2, digest("payment"), "provisional"]]
            self.assertEqual(idx.find("trip", "qwen", uid, pred), result)
            self.assertFalse(idx.find("other", "qwen", uid, pred))
            self.assertFalse(idx.find("trip", "qwen", uid, "arrive"))
            self.assertFalse(idx.resolve("trip", "she"))
            self.assertFalse(idx.resolve("trip", "Jo", uid))
            self.assertEqual(idx.compile("trip", "When did she pay?"), ("", ""))
            idx.register("trip", {"name": "Mara", "id": digest("other")})
            self.assertFalse(idx.resolve("trip", "Mara"))
            self.assertEqual(idx.find("trip", "qwen", uid, pred), result)
            self.assertEqual(idx.resolve("trip", "Mara", uid), uid)
            self.assertFalse(idx.resolve("other", uid=uid))
            with self.assertRaises(ValueError):
                idx.register("trip", {"name": "she", "id": digest("other-2")})
            with self.assertRaises(ValueError):
                idx.ingest("trip", info, "B")
            idx.register("other", {"name": "Mara", "id": digest("other-3")})
            self.assertEqual(idx.resolve("other", "Mara"), digest("other-3"))
            self.assertEqual(db.run("MATCH (p:PersonHandle) RETURN count(p)"), [[3]])

    def test_caller(self):
        from independent_gate import features
        from subject_caller import bind, details

        caller = ("trip", digest("caller"))
        self.assertTrue(bind("trip", caller, "when I met Michael"))
        self.assertIsNone(bind("other", caller, "when I met Michael"))
        self.assertIsNone(bind("trip", caller, "my repair"))
        self.assertIsNone(bind("trip", None, "I paid"))

        def record(s):
            return {"quote": s, "terms": features(s), "keys": []}

        self.assertFalse(
            details("I met Michael at the cafe", record("I met Kristen at the cafe"))
        )
        self.assertTrue(
            details(
                "I met Michael at the cafe",
                record("I met Michael at the cafe on March 10."),
            )
        )
        self.assertFalse(
            details("I reordered size 11.5", record("I reordered size 11 on May 5."))
        )
        self.assertFalse(details("I met", record("I met Michael")))
