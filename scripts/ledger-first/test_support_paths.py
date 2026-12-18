import unittest

from support_controls import example
from support_paths import ARMS, case, decide, leaf, path, scoped, summarize
from support_trial import exercise, visible


class SupportTests(unittest.TestCase):
    def setUp(self):
        self.stale = leaf("v1", "A")
        self.witness = leaf("w", "B")
        self.repeated = leaf("v2", "A")

    def test_claim(self):
        matching = ("bike", "finish")
        other = ("bike", "start")
        self.assertEqual(
            decide(
                scoped(
                    matching,
                    "wed",
                    [self.stale],
                    [
                        (matching, path("wed", self.witness)),
                        (other, path("tue", self.witness)),
                    ],
                )
            ),
            "keep",
        )
        self.assertEqual(
            decide(
                scoped(
                    matching, "wed", [self.stale], [(other, path("wed", self.witness))]
                )
            ),
            "review",
        )

    def test_no_unearned_support(self):
        for p in [
            path("wed"),
            path("wed", self.stale, self.witness),
            path("wed", self.repeated, self.witness),
            path("wed", leaf("", "B")),
            path("wed", leaf("unknown", "")),
            path("wed", self.witness, ready=False),
        ]:
            with self.subTest(p=p):
                self.assertEqual(decide(case("wed", [self.stale], [p])), "review")
        self.assertEqual(
            decide(case("wed", [leaf("a", "")], [path("wed", self.witness)])), "review"
        )
        with self.assertRaises(ValueError):
            decide({}, "count")

    def test_live_dissent(self):
        receipt = path("wed", self.witness)
        other = path("thu", self.repeated)
        for n in (1, 25):
            self.assertEqual(
                decide(case("wed", [self.stale], [receipt] * n + [other])), "conflict"
            )
        self.assertEqual(decide(case("wed", [self.stale], [other])), "recompute")
        self.assertEqual(
            decide(case("wed", [self.stale], [receipt, path("thu", self.stale)])),
            "keep",
        )

    def test_readings(self):
        cases = {name: (t, want) for name, t, want in example()}
        self.assertEqual(len(cases), 17)
        for name, (t, want) in cases.items():
            self.assertEqual(decide(t), want, name)
        self.assertEqual(
            [decide(cases["failed edit"][0], a) for a in ARMS], ["keep"] * 3
        )
        self.assertEqual(decide(cases["reversal"][0]), "recompute")
        self.assertEqual(decide(cases["receipt after reversal"][0]), "keep")

    def test_lineage_in_output(self):
        rows = []
        tests = []
        source = {"key1": (1, "q1"), "key2": (2, "q2")}
        exercise("test", "elapsed", "3", [source], "user", rows, tests)
        self.assertEqual(len(rows), 12)
        for r, t in zip(rows, tests, strict=True):
            self.assertEqual(r.get("withdrawn"), t["changed"][0]["version"])
            self.assertEqual(r["version"], decide(t, "version"))
        a = list(summarize(rows, "group"))
        self.assertEqual(sum(x["false_keep"] for x in a), 2)
        self.assertEqual(sum(x["lost_keep"] for x in a), 2)
        self.assertTrue(visible("[Turn 1] q1 [Turn 2] q2", source))
        self.assertFalse(visible("[Turn 1] q1 q2", source))
        with self.assertRaises(ValueError):
            exercise("test", "a", "5", [{"id": (1, "x" * 16000)}], "u", [], [])

    def test_revision_reaches_claim(self):
        from support_trial import inspect

        for changes, unresolved in [({"v1"}, 1), ({"unrelated"}, 0)]:
            info = {"challenged": 0, "affected": 0, "unresolved": 0, "preserved": 0}
            observed = []
            inspect(
                "test",
                "a",
                "6",
                [{"v1": (1, "dated claim")}],
                "user",
                changes,
                observed,
                [],
                [],
                info,
            )
            self.assertEqual(
                info,
                {
                    "challenged": 1,
                    "affected": unresolved,
                    "unresolved": unresolved,
                    "preserved": 0,
                },
            )
            self.assertEqual(decide(observed[0]), "review" if unresolved else "keep")

    def test_mislabeled_support(self):
        from support_repeats import noise

        rows, tests = [], []
        exercise("demo", "a", "5", [{"id": (1, "statement")}], "speaker", rows, tests)
        pairs = list(noise(rows, tests))
        self.assertEqual(
            [(r["expected"], r["actual"]) for r, _ in pairs],
            [("review", "keep"), ("keep", "review"), ("keep", "review")],
        )
        for row, t in pairs:
            self.assertEqual(row["actual"], decide(t))
            self.assertEqual(row["withdrawn"], "id")
