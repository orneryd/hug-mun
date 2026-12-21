import json, unittest
from fresh import panel
from trial import HERE, walk
from grade_scope import grade, truth, sign
from verify import sequence
from contract import decide
import numpy as np


class Scope(unittest.TestCase):
    def test_registry(self):
        cases = list(panel())
        self.assertEqual(
            cases,
            list(map(json.loads, (HERE / "panel.jsonl").read_text().splitlines())),
        )
        self.assertEqual(len({c["question"] for c in cases}), 40)
        for c in cases:
            self.assertFalse({"complete", "total", "count"} & c["req"].keys())
            rows = [e["row"] for e in c["archive"]]
            self.assertEqual(len(set(r["id"] for r in rows)), len(rows))
            d = decide(rows, **c["req"], complete=True)
            self.assertEqual([d["status"], d["basis"], d["values"]], c["key"])
            self.assertEqual(sorted(r["id"] for r in d["evidence"]), truth(c))
            self.assertEqual(
                sorted(rows[j]["id"] for t, j in sequence(c) if t <= c["req"]["known"]),
                truth(c),
            )

    def test_unread_conflict(self):
        c = list(panel())[31]
        rows = [c["archive"][i]["row"] for _, i in sequence(c)]
        self.assertEqual(
            decide(rows[:3], complete=False, **c["req"])["status"], "unknown"
        )
        self.assertEqual(
            decide(rows[:3], complete=True, **c["req"])["status"], "supported"
        )
        self.assertEqual(
            decide(rows, complete=True, **c["req"])["status"], "contradiction"
        )

    def test_operator_stop(self):
        c = next(panel())
        actions = []

        def send(x):
            actions.append(x["op"])
            return dict(ID="next", Flags=[0] * 6, Owner="hidden")

        result = walk(
            send,
            c["question"],
            c["req"],
            [],
            "stock",
            False,
            [],
            np.zeros((10, 4), int),
            lambda *_: None,
        )
        self.assertEqual(actions, ["start", "advance"])
        self.assertEqual(result["end"], "open")
        self.assertEqual(result["decision"], ["unknown", [], []])

    def test_wrong_body(self):
        c = next(panel())
        for changed in [
            dict(subject="other"),
            dict(recorded=3),
            dict(scope="other"),
            dict(predicate="other"),
        ]:

            def send(x):
                if x["op"] == "read":
                    return dict(
                        next(h["row"] for h in c["archive"] if h["row"]["id"] == "u1"),
                        **changed,
                    )
                return dict(ID="next", Flags=[0] * 6, Owner="hidden", Tick=2)

            r = walk(
                send,
                c["question"],
                c["req"],
                [],
                "cursor",
                False,
                [],
                np.zeros((10, 4), int),
            )
            self.assertEqual((r["end"], r["decision"]), ("gap", ["unknown", [], []]))

    def test_replay(self):
        root = HERE.parents[1] / "notes/ai-generated/scope-end/results"
        actual = grade(root / "raw.jsonl")
        self.assertEqual(
            json.loads(json.dumps(actual)),
            json.loads((root / "scores.json").read_text()),
        )
        self.assertEqual(sign({1, 2}, set())["p"], 0.5)
        self.assertEqual(actual["arms"]["cursor"], actual["arms"]["fixed_next"])
        self.assertEqual(actual["arms"]["cursor"]["exact"], [12, 25, 35, 40])
