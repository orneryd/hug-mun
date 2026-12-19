"""Constructed contrasts, separate from any corpus and answer key."""

import unittest
from datetime import date

from fact_times import DUE, OCCURRED, SCHEDULED, evaluate
from fact_times_trial import bind, fact, pair
from qualified_rules import decide, mention, parse, verify_gate
from qualified_trial import extend

SOURCE = "I completed the Atlas review on TARGET"
DONOR = "I just completed the Atlas review on TARGET"
PLAN = "I've scheduled the Atlas review for TARGET , pending funding and approval"


def item(t=1, y=0, text=SOURCE, scope="A", day=28):
    return mention(scope, t, 2, day, y, text.split())


def check(src, *others, cut=4, years=True, plans=True):
    return {
        "source": src,
        "candidates": list(others),
        "cut": cut,
        "years": years,
        "plans": plans,
    }


class QualifiedTest(unittest.TestCase):
    def test_gate(self):
        s = item()
        d = item(2, 2024, DONOR)
        plan = item(2, 2024, PLAN)
        self.assertEqual(plan["condition"], "pending funding and approval")
        self.assertEqual(plan["role"], SCHEDULED)
        cases = [
            (check(s, d), [2024, False, True, 1]),
            (check(s, d, item(3, 2024, DONOR)), [2024, False, True, 2]),
            (check(s, d, years=False), [0, False, False, 1]),
            (check(s, d, item(3, 2025, DONOR)), [0, False, False, 2]),
            (check(item(y=2023), d), [2023, False, True, 1]),
            (check(plan), [2024, True, False, 0]),
            (check(plan, plans=False), [2024, False, False, 0]),
            (check(plan, cut=1), [2024, False, False, 0]),
            (check(item(text=PLAN), d), [0, True, False, 0]),
            (check(item(day=29), item(2, 2024, DONOR, day=29)), [2024, False, True, 1]),
        ]
        for other in [
            item(2, 2024),
            item(2, 2024, SOURCE + " , what next ?"),
            item(1, 2024, DONOR),
            item(5, 2024, DONOR),
            item(2, 2024, DONOR, "B"),
            item(2, 2024, DONOR, day=27),
            item(2, 2023, DONOR, day=29),
            item(2, 2024, DONOR.replace("Atlas", "Delta")),
            item(2, 2024, DONOR.replace("I ", "We ")),
            item(2, 2024, DONOR.replace("completed", "opened")),
            item(2, 2024, "Alex said " + DONOR),
            item(2, 0, DONOR),
            plan,
            d | {"role": DUE},
            d | {"condition": "subject to approval"},
        ]:
            cases.append((check(s, other), [0, False, False, 0]))
        cases.append(
            (
                check(
                    item(
                        text="My doctor , Dr . Jane Park , recommended new glasses on TARGET"
                    ),
                    item(
                        2,
                        2024,
                        "My doctor , Dr . Lee Chen , recommended new glasses on TARGET",
                    ),
                ),
                [0, False, False, 0],
            )
        )
        verify_gate([c for c, _ in cases])
        for c, want in cases:
            with self.subTest(c=c):
                self.assertEqual(decide(c), want)

    def test_contrasts(self):
        for sentence in [
            "I completed the Atlas review by TARGET",
            "I never completed the Atlas review on TARGET",
            "If I completed the Atlas review on TARGET",
            "I want to complete the Atlas review on TARGET",
            "I need to ship the Atlas case on TARGET",
            "I met her at home on TARGET",
            "Did I finish the Atlas case on TARGET ?",
            "Mara said I completed the Atlas review on TARGET",
            "I completed the Atlas review on TARGET ?",
            "I scheduled the Atlas review for TARGET , pending",
            "I had planned the Atlas review on TARGET",
            "I completed the Atlas review on TARGET , unless delayed",
        ]:
            with self.subTest(sentence=sentence):
                self.assertFalse(decide(check(item(1, 2024, sentence)))[2])
        self.assertEqual(parse("I need to ship the Atlas case by TARGET")[0], DUE)
        self.assertEqual(parse("I completed the target review on TARGET")[0], OCCURRED)
        self.assertNotEqual(
            parse("I completed my first review on TARGET"),
            parse("I completed my second review on TARGET"),
        )

    def test_binding(self):
        for other, year, expected in [
            (DONOR, 2024, 1),
            (DONOR, 0, None),
            (PLAN, 2024, None),
        ]:
            src = item(text=PLAN if other == PLAN else SOURCE)
            lookup = {1: src, 2: item(2, year, other)}
            f = bind(
                fact("A", 1, SCHEDULED, 10 if other == PLAN else 0, 1),
                SCHEDULED,
                True,
                True,
            )
            b = bind(
                fact("A", 3, OCCURRED, date(2024, 2, 29).toordinal(), 3),
                OCCURRED,
                True,
                True,
            )
            req = pair(f, b, 3, True)
            asks = {"a": parse("I completed the Atlas review", True), "b": (0, "", "")}
            lookup[3] = item(3, 2024, "I posted the Atlas files on TARGET", day=29)
            extend(
                "A",
                {"a_slot": "2", "b_slot": "6"},
                asks,
                ({}, {}),
                req,
                lookup,
                (True, True),
                [],
            )
            self.assertEqual(evaluate(req)[2], expected)

    def test_follow_up(self):
        from qualified_follow import expanded, topic

        self.assertEqual(topic("the Atlas review date"), "atlas review")
        self.assertEqual(topic("I attended the Atlas review"), "")
        self.assertEqual(topic("the date"), "")
        for verb in ("state", "mention"):
            self.assertEqual(
                expanded(f"LLM response should {verb}: 1 week and 2 days"), 9
            )
        self.assertIsNone(expanded("LLM response should mention: 13 days or 14 days"))
        self.assertIsNone(expanded("LLM response should mention: about 13 days"))
