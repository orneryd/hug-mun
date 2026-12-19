"""Boundary checks for claims, time roles and candidate sets."""

import unittest
from dataclasses import replace
from datetime import UTC, datetime, timedelta

from agreement_audit import layer, support
from agreement_dispatch import paired
from agreement_logic import claim, name_key, permit, resolve
from agreement_routes import possible, shortest
from agreement_time import Report, normalize, reconcile


class TestClaims(unittest.TestCase):
    def test_alias(self):
        k = name_key("home", "  Sasha ", "person")
        self.assertEqual(k, name_key("home", "sasha", "person"))
        with self.assertRaises(ValueError):
            name_key("home", "she", "person")
        view = {"key": k, "atTime": 3, "cut": 3}
        binding = claim(k, "p1", 3, 6, 2, 10)
        second = claim(k, "p2", 3, 6, 3, 4)
        records = [
            binding,
            second,
            dict(second, key=dict(k, scope="other"), retired=10),
            dict(second, supported=False, retired=10),
        ]
        self.assertIsNone(resolve(view, records))
        self.assertEqual(resolve(dict(view, cut=4), records), "p1")
        self.assertEqual(resolve(dict(view, cut=2), records), "p1")
        self.assertIsNone(resolve(dict(view, atTime=6), records))

    def test_partial(self):
        turns = [{"content": "It happened on March 12."}]
        self.assertEqual(support((2024, 3, 12), turns, [1]), "partial")
        self.assertEqual(layer(["partial", "full"]), "partial_year")
        self.assertEqual(layer(["partial", "unresolved"]), "needs_review")
        self.assertEqual(layer(["unresolved", "mapping"]), "unmapped")
        self.assertEqual(support((2024, 3, 11), turns, [1]), "unresolved")

    def test_civil(self):
        for raw in ("--02-29", "2024-03-01", "2024-03-01T10:00"):
            self.assertIsNone(normalize(raw).instant)
            self.assertEqual(normalize(raw).display("UTC"), raw)
        for raw in ("2025-02-29", "last August", "--04-31", "2024-01-01T09:00+05:63"):
            with self.assertRaises(ValueError):
                normalize(raw)
        zone = "America/Los_Angeles"
        for raw in ("2024-03-10T02:10", "2024-11-03T01:30", "2024-11-03T01:30+02:00"):
            with self.assertRaises(ValueError):
                normalize(raw, zone)
        a, b = [
            normalize("2024-11-03T01:30" + offset, zone)
            for offset in ("-07:00", "-08:00")
        ]
        self.assertEqual(b.instant - a.instant, timedelta(hours=1))
        self.assertEqual(b.display("America/Phoenix"), "2024-11-03T02:30:00-07:00")
        self.assertEqual(b.zone, zone)
        self.assertEqual(b.offset, timedelta(hours=-8))
        self.assertEqual(b.instant, normalize("2024-11-03T09:30Z").instant)

    def test_epsilon(self):
        m = timedelta(minutes=1)
        now = datetime(2024, 1, 2, tzinfo=UTC)

        def observation(i, origin):
            return Report(
                "e",
                "start",
                origin,
                normalize(f"2024-01-01T10:{i:02}Z"),
                3 * m,
                now,
                "shop",
            )

        a, b, c = observation(0, "a"), observation(4, "b"), observation(8, "c")

        def check(*rs):
            return reconcile(rs, 5 * m, now)

        self.assertEqual(check(a, b).estimate, observation(2, "c").stamp.instant)
        self.assertEqual(check(a, a).timing, "one_origin")
        self.assertEqual(check(a, replace(b, origin="a")).timing, "check_revision")
        self.assertEqual(check(a, replace(b, role="deadline")).timing, "separate")
        self.assertEqual(check(a, replace(b, event="f")).timing, "separate")
        self.assertEqual(check(a, replace(b, recorded=now + m)).timing, "one_origin")
        self.assertEqual(
            check(a, replace(b, stamp=normalize("--03-02"))).timing, "unresolved"
        )
        self.assertEqual(check(a, replace(b, place="park")).location, "conflict")
        self.assertEqual(check(a, replace(b, radius=5 * m)).timing, "review")
        self.assertEqual(check(a, b, c).timing, "conflict")
        self.assertEqual(
            check(*(replace(r, radius=6 * m) for r in (a, b, c))).timing, "review"
        )
        self.assertEqual(
            check(replace(a, radius=0 * m), replace(b, radius=0 * m)).timing, "conflict"
        )
        self.assertFalse(
            permit(
                4,
                [
                    {"origin": x, "value": v, "radius": 2}
                    for v, x in zip((0, 0, 4), "abc")
                ],
            )
        )

    def test_common_minute(self):
        dist = shortest([("A", "B", 5), ("B", "C", 5)])
        self.assertEqual(dist["A", "C"], 10)
        obs = {"place": "B", "minute": 5, "pattern": "A?", "received": 8}
        anchors = [("x", "AB", "A", 1, 1), ("x", "AB", "A", 9, 10)]
        self.assertEqual(possible(obs, anchors, dist, 8, True), ["x"])
        self.assertEqual(possible(obs, anchors[1:], dist, 10, True), ["x"])
        self.assertEqual(possible(obs, anchors, dist, 10, True), [])
        self.assertEqual(possible(obs, anchors, dist, 10, False), ["x"])
        self.assertIsNone(possible(dict(obs, minute=-1), anchors, dist, 10, True))
        self.assertEqual(possible(dict(obs, received=5), anchors, dist, 8, True), [])

    def test_unit_clock(self):
        a, b, c = [f"2024-01-22T10:0{i}:00" for i in range(3)]
        stats = paired([("e", a, b, a, c), ("e", a, b, a, ""), ("f", a, c, a, b)])
        self.assertEqual(stats["only_event_clock_flags"], 1)
        self.assertEqual(stats["both_clocks_flag"], 1)
        self.assertEqual(stats["complete"], 2)
        self.assertEqual(stats["incomplete"], 1)


if __name__ == "__main__":
    unittest.main()
