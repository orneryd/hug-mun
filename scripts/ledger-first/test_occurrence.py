"""Exercise the compiled policy, including adversarial authority boundaries."""

import itertools
import unittest

from occurrence import event, gate
from occurrence_history import change, cues, permit


class TestOccurrence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server = gate()
        cls.execute = staticmethod(server.__enter__())
        cls.addClassCleanup(server.__exit__, None, None, None)

    def test_matrix(self):
        entries = []
        expected = []
        for seq, (intent, attempt, denied, outcome, impact) in enumerate(
            itertools.product(
                [
                    "report",
                    "request",
                    "plan",
                    "question",
                    "conditional",
                    "example",
                    "uncertain",
                ],
                [True, False],
                [True, False],
                ["success", "failure", "mixed", "unknown"],
                ["changed", "unchanged", "unknown"],
            ),
            1,
        ):
            flags = {v: True for v in (outcome, impact) if v != "unknown"}
            signals = cues(intent, attempted=attempt, denied=denied, **flags)
            changes = [change("frame", "bent")]
            entries.append(event(seq, str(seq), signals, changes))
            happens = intent == "report" and attempt and not denied
            expected.append(
                (
                    happens,
                    outcome if happens else "unknown",
                    impact if happens else "unknown",
                    changes if happens and impact == "changed" else [],
                )
            )
        reply = self.execute(entries, list(map(permit, entries)))
        self.assertEqual(len(expected), 336)
        for (i, (d, w)), want in zip(reply["rows"], expected, strict=True):
            self.assertEqual(
                (d["occurrence"] == "happened", d["outcome"], d["impact"], w), want, i
            )

    def test_atomic_and_bound(self):
        changes = [change("status", "broken"), change("frame", "bent")]
        e = event(1, "s", cues(asserted=True, failure=True, changed=True), changes)
        good = permit(e)
        for a in [
            [],
            [{**good, "source": "t"}],
            [{**good, "recorded": 2}],
            [{**good, "exact": changes[:1]}],
            [{**good, "exact": [changes[0], change("frame", "fixed")]}],
        ]:
            self.assertEqual(self.execute([e], a)["rows"][0][1][1], [])
        for invalid in (
            changes + [change("frame", "fixed")],
            changes + [change("", "ok")],
            [{**changes[0], "evidence": ""}],
        ):
            bad = {**e, "proposed": invalid}
            self.assertEqual(self.execute([bad], [permit(bad)])["rows"][0][1][1], [])
        self.assertEqual(self.execute([e], [good])["rows"][0][1][1], changes)

    def test_conflict_history_and_replay(self):
        entries = [
            event(i, str(i), c, [change("status", str(i))])
            for i, c in enumerate(
                [
                    cues(asserted=True, changed=True),
                    cues(
                        attempted=True,
                        failure=True,
                        success=True,
                        changed=True,
                        unchanged=True,
                    ),
                    cues(attempted=True, failure=True, changed=True),
                    cues(asserted=True, success=True),
                    cues(denied=True),
                ],
                1,
            )
        ]
        queries = [{"known": t, "subject": "bike", "field": "status"} for t in range(6)]
        auth = list(map(permit, entries))
        first = self.execute(entries, auth, queries)
        self.assertEqual(first["answers"], [None, "1", "1", "3", "3", "3"])
        self.assertEqual(
            first["rows"][1][1][0],
            {"occurrence": "happened", "outcome": "unknown", "impact": "unknown"},
        )
        self.assertEqual(first["rows"][-1][1][0]["occurrence"], "denied")
        self.assertEqual(first, self.execute(entries * 2, auth, queries))
        self.assertEqual(
            first["answers"][:3],
            self.execute(entries[:2], auth, queries[:3])["answers"],
        )
