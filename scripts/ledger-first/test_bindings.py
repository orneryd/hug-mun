"""Constructed sentences and manually supplied pointers. No model inference."""

import unittest

from binding_rules import checks, elapsed, query, rank, select, source, usable
from binding_trial import activity, link, verify
from reconstruct_rules import judge


def report(
    text="Mara paid Lee for repairs on TARGET",
    actor=1,
    action=2,
    obj=5,
    kind=1,
    day=100,
):
    ws = text.split()
    code = [[kind, 1, actor, action, obj, ws.index("TARGET"), 0]]
    ((c, ok),) = judge(ws, code, 2026 if day else 0)
    assert ok
    fields, terms, safe = source(ws, c, obj)
    return {
        "fields": fields,
        "terms": terms,
        "safe": safe,
        "scope": "dialogue",
        "uid": 1,
        "owner": 1,
        "ordinal": day,
    }


def ask(text="Mara paid Lee for repairs", actor=1, action=2, role="occurrence"):
    ws = text.split()
    return query(
        ws,
        {
            "lo": 1,
            "hi": len(ws),
            "actor": actor,
            "action": action,
            "ordinal": 0,
            "role": role,
        },
    )


class TestBindings(unittest.TestCase):
    def test_contrasts(self):
        tests = []
        for q, field in [
            (ask(), None),
            (ask("Lee paid Mara for repairs"), "actor"),
            (ask("Mara was paid by Lee for repairs", action=3), "role"),
            (ask("Mara paid Lee for supplies"), "object"),
            (ask(role="deadline"), "time"),
            (ask("Mara paid Lee for first repairs"), "order"),
            (ask("She paid Lee for repairs"), "actor"),
        ]:
            pool = rank(q, [report()], tests)
            self.assertTrue(pool["pooled"])
            self.assertEqual(bool(pool["strict"]), field is None)
            self.assertEqual(
                {k for k, v in checks(tests[-1]).items() if not v},
                {field} if field else set(),
            )
        x = report("Mara sold bicycles on TARGET", obj=3)
        pool = rank(ask("Mara repaired bicycles"), [x], tests)
        self.assertTrue(pool["pooled"])
        self.assertFalse(pool["strict"])
        self.assertEqual({k for k, v in checks(tests[-1]).items() if not v}, {"action"})
        verify(tests, [])

    def test_competing_and_missing(self):
        q = ask()
        x = report()
        y = report(day=101) | {"uid": 2, "owner": 2}
        self.assertIsNone(select(rank(q, [x, y], [])["strict"]))
        y["terms"] = y["terms"] & {"repair"}
        chosen = select(rank(q, [x, y], [])["strict"])[1]
        self.assertEqual(chosen["count"], 2)
        self.assertFalse(usable(chosen))
        self.assertFalse(usable(select(rank(q, [report(day=0)], [])["strict"])[1]))
        for w in ("never", "almost"):
            item = report(f"Mara {w} paid Lee for repairs on TARGET", action=3, obj=6)
            self.assertFalse(item["safe"])

    def test_time(self):
        q = ask("Mara booked repairs", role="decision")
        booked = report("On TARGET Mara booked repairs", actor=3, action=4, obj=5)
        planned = report("Mara booked repairs for TARGET", obj=3, kind=2)
        self.assertEqual(select(rank(q, [booked, planned], [])["strict"])[0], booked)
        self.assertTrue(booked["safe"])
        self.assertFalse(report("Mara booked repairs on TARGET", obj=3)["safe"])
        self.assertFalse(
            report("On TARGET Mara will book repairs", actor=3, action=5, obj=6)["safe"]
        )
        self.assertFalse(planned["safe"])
        self.assertEqual(
            report("I registered for a workshop on TARGET")["fields"]["timeRole"], 0
        )
        self.assertEqual(
            report("Mara completed repairs by TARGET", obj=3, kind=3)["fields"][
                "timeRole"
            ],
            4,
        )
        self.assertFalse(
            rank(ask("Mara attended repairs"), [booked, planned], [])["strict"]
        )

    def test_interval(self):
        a = select(rank(ask(), [report()], [])["strict"])[1]
        b = a | {"day": 107, "slot": 2, "owner": 2}
        pairs = [
            link(a, b, {100: 103, 103: 107}),
            link(a, b, {}),
            link(b, a, {100: 107}),
        ]
        for bad in [
            {"scope": "other"},
            {"owner": 1},
            {"slot": 1, "owner": 1},
            {"safe": False},
            {"count": 2},
            {"day": 0},
            {"test": b["test"] | {"kind": 3, "timeRole": 3}},
            {"test": b["test"] | {"kind": 4, "timeRole": 4}},
        ]:
            pairs.append({"a": a, "b": b | bad, "path": True})
        self.assertEqual([elapsed(p) for p in pairs], [7] + [0] * (len(pairs) - 1))
        verify([], pairs)

    def test_reports(self):
        ws = ["I", "saw", "a", "van", "at", "TARGET"]
        code = [[1, 1, 1, 2, 4, 5, 0]]
        self.assertEqual(activity(ws, code, 6, 6, []), "witness")
        self.assertEqual(activity(ws, code, 6, 8, []), "unknown")
        self.assertEqual(
            activity(ws, code + [[7, 0, 0, 0, 0, 0, 0]], 6, 6, []), "relay"
        )
        self.assertEqual(
            activity(
                ["A", "van", "passed", "Ash", "at", "TARGET"],
                [[1, 1, 2, 3, 4, 5, 0]],
                6,
                6,
                [],
            ),
            "mover",
        )
        self.assertEqual(
            activity(
                ["I", "passed", "Ash", "at", "TARGET"],
                [[1, 1, 1, 2, 3, 4, 0]],
                6,
                6,
                [],
            ),
            "unknown",
        )

    def test_contractions(self):
        for word, who in [
            ("I've", "speaker"),
            ("I’m", "speaker"),
            ("I'll", "speaker"),
            ("we’ve", "group"),
            ("We’ve", "group"),
            ("we're", "group"),
            ("he's", ""),
            ("my", ""),
        ]:
            ws = [word, "completed", "repairs", "on", "TARGET"]
            q = query(
                ws[:3],
                {
                    "lo": 1,
                    "hi": 3,
                    "actor": 1,
                    "action": 2,
                    "ordinal": 0,
                    "role": "completion",
                },
                True,
            )
            self.assertEqual(q[0]["who"], who)
            ((c, _),) = judge(ws, [[1, 1, 1, 2, 3, 4, 0]], 2026)
            old, terms, prior_safe = source(ws, c, 3)
            new, after, safe = source(ws, c, 3, True)
            self.assertEqual(new, old | {"actor": who})
            self.assertEqual(terms, after)
            if who:
                self.assertEqual(safe, word in ("I've", "We’ve"))
                self.assertFalse(safe and not prior_safe)
        for word, verb in [("I'm", "planning"), ("I'll", "complete")]:
            ws = [word, verb, "repairs", "on", "TARGET"]
            ((c, _),) = judge(ws, [[2, 1, 1, 2, 3, 4, 0]], 2026)
            fields, _, safe = source(ws, c, 3, True)
            self.assertEqual(fields["actor"], "speaker")
            self.assertEqual(fields["timeRole"], 3)
            self.assertFalse(safe)
