import os
import tempfile
import unittest
from itertools import product
from pathlib import Path

from answer_dispatch import place, positions
from answer_gate import verify
from answer_passages import clause, direct, fact, ledger, request, roles
from answer_trial import stage
from attach_infer import contexts


def record(uid, text):
    (a, b, month, day, year), words = next(contexts(text))
    return {
        "uid": uid,
        "scope": "demo",
        "turn": uid,
        "text": text,
        "start": a,
        "end": b,
        "month": month,
        "day": day,
        "year": year,
        "window": " ".join(words),
        "attached": "",
        "prior": "untrusted",
    }


def query(uid, value=1):
    f = {
        "id": uid,
        "value": value,
        "role": 2,
        "scope": 1,
        "grounded": True,
        "matched": True,
        "checked": True,
    }
    return {"scope": 1, "role": 2, "facts": [f], "lead": uid}


class AnswerTests(unittest.TestCase):
    def test_authority(self):
        tests = []
        answers = []
        base = query(1)
        for flags, scope, role, n, lead in product(
            product([True, False], repeat=3), [1, 2], [2, 5], [0, 1, 2], [0, 1, 2]
        ):
            f = (
                base["facts"][0]
                | dict(zip(["grounded", "matched", "checked"], flags, strict=True))
                | {"scope": scope, "role": role}
            )
            choice = base | {"lead": lead, "facts": [f] * n}
            ok = all(flags) and scope == 1 and role == 2 and n == 1 and lead == 1
            tests.append({"left": choice, "right": query(2, 4)})
            answers.append([int(ok), 2, 4 if ok else 0])
        self.assertEqual(verify(tests), answers)
        self.assertEqual(len(tests), 288)

    def test_endpoints(self):
        q = query(1, 4)
        other = query(2, 1)
        foreign = other | {"scope": 2, "facts": [other["facts"][0] | {"scope": 2}]}
        self.assertEqual(
            verify(
                [
                    {"left": q, "right": r}
                    for r in [other, q, foreign, query(2, 0), query(2, 4)]
                ]
            ),
            [[1, 2, 4], [1, 1, 0], [1, 2, 0], [1, 2, 0], [1, 2, 1]],
        )
        self.assertEqual(stage(query(2, 0)), "partial")

    def test_clause(self):
        for phrase in [
            "I never finished repairs on TARGET .",
            "I finished on OTHER before TARGET .",
            "Did I finish on TARGET ?",
            "I might have finished on TARGET .",
            "Repairs were completed by TARGET .",
        ]:
            self.assertEqual(direct(clause(phrase)), 0)
        self.assertEqual(direct(clause("Repairs were scheduled for TARGET .")), 4)
        self.assertEqual(direct(clause("Repairs were due on TARGET .")), 5)
        self.assertEqual(direct(clause("I finished repairs on TARGET .")), 2)
        self.assertEqual(request("the deadline for repairs"), 5)
        self.assertEqual(
            roles(
                {
                    "window": "I finished repairs on TARGET .",
                    "attached": "status=N role=denied",
                },
                True,
            ),
            set(),
        )

    def test_integration(self):
        lab = os.getenv("ANSWER_LAB")
        if not lab:
            self.skipTest("requires the pinned NornicDB probe")
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder)
            (work / "ledgerprobe").symlink_to(Path(lab) / "ledgerprobe")
            records = {
                1: record(1, "Mara finished repairs on February 28, 2024."),
                2: record(2, "Mara finished testing on March 1, 2024."),
            }
            packet = {
                "evidence": "\n".join(
                    f"[Turn {i}] " + x["text"] for i, x in records.items()
                )
            }
            checked = ledger(records, work, "explicit")
            self.assertEqual(checked, {1: {2}, 2: {2}})
            pair = {}
            for name, uid, ref in [
                ("left", 1, "Mara finished repairs"),
                ("right", 2, "Mara finished testing"),
            ]:
                facts = [
                    fact(r, "demo", 1, ref, packet, checked) for r in records.values()
                ]
                pair[name] = {
                    "scope": 1,
                    "role": request(ref),
                    "lead": uid,
                    "facts": [facts[uid - 1]],
                }
            self.assertEqual(verify([pair]), [[1, 2, 3]])
            pair["left"]["facts"].append(pair["left"]["facts"][0] | {"id": 3})
            self.assertEqual(verify([pair]), [[0, 2, 0]])
            for x in records.values():
                self.assertFalse(
                    fact(x, "demo", 1, "Mara", {"evidence": ""}, checked)["grounded"]
                )

    def test_report(self):
        self.assertEqual(positions("Plate starts A3.", "A3C45"), "A3???")
        self.assertEqual(positions("Ends in 19.", "???19"), "???19")
        self.assertEqual(positions("Read A3C45 but glare was bad.", "A3C45"), "?????")
        self.assertEqual(
            positions("First character A. First character B.", "A????"), "?????"
        )
        self.assertEqual(place("Pine toward Lake", {"Lake": "L", "Pine": "P"}), "P")
        self.assertEqual(place("Pine or Lake", {"Lake": "L", "Pine": "P"}), "")
