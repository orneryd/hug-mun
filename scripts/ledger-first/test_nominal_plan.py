import unittest
from itertools import product

from answer_gate import evaluate
from event_trial import reduce_pool
from nominal_plan import compare, extract, ingest, propose, use, verify
from nominal_trial import expand


class NominalTest(unittest.TestCase):
    def parse(self, text, titles=True):
        return extract(text, 312, titles, [])

    def test_description(self):
        text = "I'm nervous about my first dental appointment with Dr . Lin on TARGET , what should I expect ?"
        self.assertIsNone(self.parse(text, False))
        x = self.parse(text)
        self.assertEqual(
            [x[k] for k in ("owner", "ordinal", "topic", "peer", "stamp")],
            ["my", "first", "dental appointment", "dr lin", 312],
        )
        x = self.parse("Mara’s second repair appointment with Jules on TARGET")
        self.assertEqual(
            (x["owner"], x["ordinal"], x["peer"]), ("mara's", "second", "jules")
        )
        self.assertEqual(self.parse("Our 3rd workshop is on TARGET")["ordinal"], "3rd")
        self.assertEqual(self.parse("The rehearsal on TARGET")["stamp"], 312)
        self.assertEqual(
            self.parse("I have my exam on TARGET . Is it difficult ?")["topic"], "exam"
        )

    def test_blocked(self):
        for s in [
            "Did I miss my appointment on TARGET ?",
            "If my workshop on TARGET happens , I'll call",
            "My exam on TARGET was cancelled",
            "My exam on TARGET , but it was cancelled",
            "I might have my interview on TARGET",
            "My appointment with Dr . Lin on TARGET never happened",
            "My appointment on TARGET or OTHER",
            "I want my appointment on TARGET",
            "I missed my class on TARGET",
            "I attended my lesson on TARGET",
            "Their appointment on TARGET",
            "My visit before TARGET",
            "The deadline for my visit on TARGET",
            "My class with him on TARGET",
            "My bicycle on TARGET",
            "It's a possibility to have the meeting on TARGET",
            "My cancelled appointment on TARGET",
            "My first and second interviews on TARGET",
            "My exam on TARGET is tentative",
            "I rescheduled my session for TARGET",
            "My appointment is not on TARGET",
            "I forgot to book my appointment on TARGET",
            "My appointment on TARGET , what if it rains ?",
        ]:
            with self.subTest(s=s):
                self.assertIsNone(self.parse(s))

    def test_request(self):
        f = {"scope": 1, "grounded": True}
        q = {"scope": 1, "role": 4}
        plan = self.parse("My first sailing class with Mara on TARGET")

        def code(ref, role=4):
            return use(compare(plan, ref, q | {"role": role}, f, False))

        self.assertEqual(code("my first sailing class"), 2)
        self.assertEqual(code("my second sailing class"), 0)
        self.assertEqual(code("my first sailing class with Lena"), 0)
        self.assertEqual(code("Mara's first sailing class"), 0)
        self.assertEqual(code("my first art class"), 0)
        self.assertEqual(code("my first sailing class", 1), 1)
        self.assertEqual(code("my first sailing class", 3), 1)
        self.assertNotEqual(code("I booked my first sailing class"), 2)
        self.assertNotEqual(code("my rescheduled sailing class"), 2)
        plan = self.parse("My sailing class on TARGET")
        self.assertEqual(code("my first sailing class"), 0)

    def test_calendar(self):
        r = {"uid": 1, "window": "My class on TARGET", "year": 0, "month": 2, "day": 29}
        self.assertEqual(ingest([r], True, [])[1]["stamp"], 229)
        with self.assertRaises(ValueError):
            ingest([r | {"year": 2025}], True, [])

    def test_model(self):
        phrases = []
        for a, b, c, d, e in product(
            [False, True], [False, True], [False, True], [False, True], [229, 20240229]
        ):
            p = {"definite": a, "activity": b, "direct": c, "blocked": d, "stamp": e}
            self.assertEqual(propose(p), e if a and b and c and not d else 0)
            phrases.append(p)
        requests = []
        for role, person, order, scope, flags in product(
            range(6), range(3), range(3), (1, 2), range(16)
        ):
            x = {
                "plan": 229,
                "scope": scope,
                "expected": 1,
                "grounded": bool(flags & 1),
                "topic": bool(flags & 2),
                "owner": 1,
                "wantedOwner": person,
                "ordinal": 1,
                "wantedOrdinal": order,
                "requested": role,
                "extraRole": bool(flags & 4),
                "existing": bool(flags & 8),
            }
            expected = 0
            if scope == 1 and person != 2 and order != 2 and flags & 3 == 3:
                expected = 2 if role == 4 and flags == 3 else 1
            self.assertEqual(use(x), expected)
            requests.append(x)
        verify(phrases, requests)

    def test_decision_and_conflict(self):
        f = {
            "scope": 3,
            "grounded": True,
            "checked": False,
            "matched": False,
            "role": 0,
            "value": 21000,
        }
        q = {"scope": 3, "lead": 9, "role": 4, "facts": [f | {"id": 9}, f | {"id": 10}]}
        plan = self.parse("My first sailing class with Mara on TARGET") | {
            "stamp": 20260312
        }
        right = {
            "scope": 3,
            "lead": 3,
            "role": 1,
            "facts": [f | {"id": 3, "role": 1, "matched": True, "checked": True}],
        }
        for request, plans, expected in [
            (4, {9: plan}, 9),
            (4, {9: plan, 10: plan}, 0),
            (4, {10: plan}, 0),
            (3, {9: plan}, 0),
            (1, {9: plan}, 0),
        ]:
            trial, xs = expand(
                q | {"role": request},
                [],
                "my first sailing class",
                plans,
                0,
                [],
                [],
                {},
            )
            left, _ = reduce_pool(trial, xs, True, True, [])
            self.assertEqual(evaluate({"left": left, "right": right}), [expected, 3, 0])
