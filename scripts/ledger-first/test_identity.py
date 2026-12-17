"""Exercise the same Lean executable as the ingestion experiments."""

import itertools
import unittest

from clauses import NOTES, csv_rows
from identity import EXE, kernel, materialize, pair, ref
from identity_trial import deterministic, stimulus


class TestIdentity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service = kernel()
        cls.gate = staticmethod(cls.service.__enter__())
        cls.addClassCleanup(cls.service.__exit__, None, None, None)

    def test_boundary(self):
        requests = []
        expected = []
        for a, b, owner, scope, flag, vote in itertools.product(
            ("", "1", "2"),
            ("", "1", "2"),
            ("me", "other"),
            ("a", "b"),
            (True, False),
            ("same", "different", "unknown"),
        ):
            x = ref("a", "me", "1", "bike", a)
            y = ref(scope, owner, "2", "bike", b)
            requests.append(pair(x, y, flag, vote))
            if scope != "a" or owner != "me" or vote == "different":
                expected.append("reject")
            elif flag or vote == "unknown":
                expected.append("review")
            elif not a or not b:
                expected.append("candidate")
            elif a != b:
                expected.append("reject")
            else:
                expected.append("verified")
        result = self.gate(requests)
        self.assertEqual(len(expected), 216)
        self.assertEqual(result, {"history": [], "held": False, "decisions": expected})

    def test_vote_cannot_inject_an_id(self):
        x = ref("s", "speaker", "1", "car")
        y = ref("s", "speaker", "2", "car")
        for vote in ({"binding": "A"}, "verified", "same\n", "", None):
            with self.assertRaises(ValueError):
                pair(x, y, vote=vote)
        for field in ("scope", "source", "kind", "owner"):
            updated = dict(y)
            updated[field] = ""
            self.assertNotIn(
                self.gate([pair(x, updated)])["decisions"][0], ("candidate", "verified")
            )

    def test_replay_votes(self):
        recorded = list(csv_rows(NOTES / "ledger-identity" / "synthetic.csv"))
        inputs = list(csv_rows(EXE.parent / "pairs.csv"))
        self.assertEqual(len(recorded), 24)
        for i, (row, source) in enumerate(zip(recorded, inputs, strict=True)):
            self.assertEqual(int(row["case"]), i)
            self.assertEqual(row["expected"], source["expected"])
            candidates = deterministic(stimulus(source))
            for field, vote in (("rules", "same"), ("assisted", row["vote"])):
                res = self.gate([dict(x, vote=vote) for x in candidates])
                self.assertEqual(
                    res["decisions"], [] if row[field] == "unresolved" else [row[field]]
                )
                self.assertEqual(res["history"], [])
                self.assertNotEqual(row[field], "verified")

    def test_no_transitive_bridge(self):
        refs = [ref("s", "speaker", str(i), "bike") for i in range(4)]
        edges = [pair(x, y) for x, y in itertools.pairwise(refs)]
        edges[1]["ambiguous"] = True
        labels = self.gate(edges)["decisions"]
        tracks = materialize(edges, labels)
        self.assertEqual(tracks["0"], tracks["1"])
        self.assertEqual(tracks["2"], tracks["3"])
        self.assertNotEqual(tracks["1"], tracks["2"])
        for outcomes in (["verified"], ["candidate", "candidate"]):
            with self.assertRaises(ValueError):
                materialize([edges[0]] * len(outcomes), outcomes)

    def test_retry(self):
        anchor = ref("s", "speaker", "registry", "bike", "1")

        def request(i, revises):
            source = "e" + str(i)
            return {
                "pair": pair(anchor, dict(anchor, source=source)),
                "change": {
                    "id": str(i),
                    "scope": "s",
                    "owner": "speaker",
                    "subject": "1",
                    "source": source,
                    "field": "status",
                    "value": "pending",
                    "since": 1,
                    "recorded": i,
                    "revises": revises,
                },
            }

        batch = [request(2, "1"), request(1, "")]
        auth = [r["change"] for r in batch]
        result = self.gate([], auth, [], batch)
        self.assertTrue(result["held"])
        self.assertEqual(result["history"], [])
        self.assertEqual(self.gate([], auth, result["history"], batch), result)
        ordered = list(reversed(batch))
        accepted = self.gate([], auth, [], ordered)
        self.assertFalse(accepted["held"])
        self.assertEqual(accepted["history"], auth)
        self.assertEqual(self.gate([], auth, auth, ordered), accepted)
