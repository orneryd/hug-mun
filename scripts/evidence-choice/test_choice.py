import json, unittest, csv
import numpy as np
from choose import FIXED, cases, options, run_arm, top, HERE, relevant
from extend import dispatch
from grade import grade, sign
from fit_rank import archive


class Evidence(unittest.TestCase):
    def test_keys_and_boundary(self):
        from contract import decide

        panel = cases()
        self.assertEqual(
            panel,
            list(map(json.loads, (HERE / "panel.jsonl").read_text().splitlines())),
        )
        self.assertEqual(len(set(c["question"] for c in panel)), 36)
        for i, c in enumerate(panel):
            rows = c["initial"] + [h["row"] for h in c["cards"]]
            req = c["req"]
            self.assertEqual(len(set(r["id"] for r in rows)), len(rows))
            self.assertTrue(all(r["recorded"] <= req["known"] for r in rows))
            covered = sum(relevant(req, r) for r in rows) == c["total"]
            self.assertEqual(covered, i not in (30, 31, 32))
            d = decide(rows, **req, complete=covered)
            self.assertEqual([d["status"], d["basis"], d["values"]], c["key"])

    def test_blind(self):
        c = cases()[7]
        x = options(c["req"], c["initial"], c["cards"], [])
        y = options(
            c["req"],
            c["initial"],
            [dict(h, row={"id": "secret"}) for h in c["cards"]],
            [],
        )
        self.assertEqual(x, y)
        self.assertTrue(all(len(row) == 6 and set(row) <= {0, 1} for row in x.values()))
        self.assertEqual(top({1: [0] * 6, 0: [0] * 6}, FIXED), 0)

    def test_frontier(self):
        c = cases()[24]
        found = next(i for i, h in enumerate(c["cards"]) if h["row"]["id"] == "d1")
        nxt = next(i for i, h in enumerate(c["cards"]) if h["row"]["id"] == "d2")
        x = options(c["req"], c["initial"], c["cards"], [])
        y = options(
            c["req"], c["initial"] + [c["cards"][found]["row"]], c["cards"], [found]
        )
        self.assertNotIn(found, y)
        self.assertEqual((x[nxt][1], y[nxt][1]), (0, 1))

    def test_limits(self):
        head = np.zeros((10, 4), int)
        for i in [30, 33]:
            c = cases()[i]
            for coverage in (False, True):
                history = []

                def fetch(k):
                    self.assertNotIn(k, history)
                    history.append(k)
                    return c["cards"][k]["row"]

                result = run_arm(
                    c, c["cards"], "fixed", False, FIXED, head, fetch, coverage=coverage
                )
                ready = i == 33 and coverage
                self.assertEqual(len(history), 0 if ready else 2)
                self.assertEqual(
                    result["states"][-1]["status"], "supported" if ready else "unknown"
                )
        c = cases()[0]
        r = run_arm(
            c,
            c["cards"],
            "qwen",
            False,
            FIXED,
            head,
            lambda k: self.fail(),
            lambda *args: None,
        )
        self.assertEqual(r["opened"], [])

    def test_dispatch(self):
        with (
            HERE.parents[1] / "notes/ai-generated/temporal-agreement/reports.csv"
        ).open() as f:
            records = list(csv.DictReader(f))
        questions = list(dispatch())
        self.assertEqual(len(questions), 20)
        for c in questions:
            matches = [r for r in records if c["req"]["subject"] in r["text"]]
            self.assertEqual(len(matches), 1)
            self.assertEqual([matches[0]["source"]], c["key"][2])
            self.assertEqual([matches[0]["id"]], c["key"][1])

    def test_scores(self):
        root = HERE.parents[1] / "notes/ai-generated/evidence-choice/results"
        self.assertEqual(
            grade(root / "raw.jsonl"), json.loads((root / "summary.json").read_text())
        )
        self.assertEqual(sign(0, 0), 1)
        self.assertEqual(sign(2, 0), 0.5)
        x, y = archive(8921, 24000)
        self.assertEqual(x.shape, (24000, 6))
        self.assertEqual(y.sum(), 6036)
