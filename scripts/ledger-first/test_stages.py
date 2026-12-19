"""New synthetic examples with hand-supplied action pointers."""

import unittest

from binding_rules import rank
from binding_trial import explore
from stage_rules import edge, joint, own_day, related, revised, sighting, verify_stages
from test_bindings import ask, report


def workshop():
    registration = report("On TARGET Mara registered for pottery workshop", 3, 4, 7)
    scheduled = report("Mara booked pottery workshop for TARGET", 1, 2, 4, 2, 104) | {
        "uid": 2,
        "owner": 2,
    }
    attendance = report("Mara attended pottery workshop on TARGET", 1, 2, 4, 1, 105) | {
        "uid": 3,
        "owner": 3,
    }
    return [registration, scheduled, attendance]


def pool(question, items):
    p = rank(question, items, [])
    explore(p)
    return revised(p["ties"])


class StagesTest(unittest.TestCase):
    def test_question_order(self):
        items = workshop()
        a = pool(ask("Mara registered for pottery workshop", role="decision"), items)
        b = pool(ask("Mara attended pottery workshop"), items)
        c = pool(ask("Mara booked pottery workshop", role="schedule"), items)
        checks = []
        for l, r, ids, days in [
            (a, b, [1, 3], [100, 105]),
            (b, a, [3, 1], [105, 100]),
            (c, b, [2, 3], [0, 105]),
        ]:
            selected, n = joint(l, r, {(1, 2), (1, 3), (2, 3)})
            self.assertEqual(n, 1)
            self.assertEqual([x["uid"] for x, _ in selected], ids)
            self.assertEqual([own_day(p) for _, p in selected], days)
            checks.extend(p for _, p in selected)
        verify_stages([], checks, [])

    def test_repeated(self):
        reg, _, attended = workshop()
        two = attended | {"uid": 4, "owner": 4, "ordinal": 115}
        items = [reg, attended, two]
        a = pool(ask("Mara registered for pottery workshop", role="decision"), items)
        b = pool(ask("Mara attended pottery workshop"), items)
        (first, last), n = joint(a, b, {(1, 3), (1, 4)})
        self.assertEqual(first[0]["uid"], 1)
        self.assertIsNone(last)
        self.assertEqual(n, 2)
        (_, linked), _ = joint(a, b, {(1, 3)})
        self.assertEqual(linked[0]["uid"], 3)
        self.assertEqual(own_day(linked[1]), 0)
        same = pool(ask("Mara attended pottery workshop"), [attended])
        self.assertEqual(joint(same, same, set())[0], [None, None])

    def test_links(self):
        a, _, b = workshop()
        e = edge(a, b)
        self.assertTrue(related(e))
        negatives = [
            edge(a, b | {"scope": "outside"}),
            edge(a, b | {"uid": 1}),
            edge(a, a | {"uid": 2}),
            e | {"conflict": True},
            e | {"otherObject": "bike"},
            e | {"actor": "", "detail": False},
            e | {"second": ""},
        ]
        self.assertFalse(any(map(related, negatives)))
        early = a | {"fields": a["fields"] | {"position": "first"}}
        late = b | {"fields": b["fields"] | {"position": "second"}}
        self.assertFalse(related(edge(early, late)))
        verify_stages([e, edge(early, late), *negatives], [], [])

    def test_clocks(self):
        rows = [
            {"observed": o, "received": r, "cut": c}
            for o, r, c in [(0, 9, 10), (5, 9, 8), (5, 9, 9), (11, 9, 12), (1, 1, 1)]
        ]
        self.assertEqual(list(map(sighting, rows)), [0, 0, 5, 0, 1])
        verify_stages([], [], rows)

    def test_partial_support_does_not_supply_a_date(self):
        reg, plan, attended = workshop()
        # A planned workshop referred to by the attendance question.
        a = pool(ask("Mara registered for pottery workshop", role="decision"), [reg])
        b = pool(ask("Mara attended pottery workshop"), [plan])
        for required, n in [(2, 0), (1, 1), (0, 1)]:
            selected, count = joint(a, b, {(1, 2)}, required)
            self.assertEqual(count, n)
            self.assertEqual(own_day(selected[1][1]), 0)
        earlier = pool(ask("Mara attended pottery workshop"), [attended])
        self.assertEqual(joint(earlier, a, set())[0][0][0]["uid"], 3)
