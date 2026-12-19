"""Synthetic schedules only. Exercise the actual epoch-constrained graph."""

import os
import unittest
from itertools import product
from pathlib import Path

from client import DB
from revision_graph import attach, by_identifier, setup, snapshot, withdraw
from revision_rules import anchor, describe, ingest, linked, output, verify


def plan(uid, turn, day, scope=1, key=None):
    return {"uid": uid, "turn": turn, "stamp": day, "scope": scope, "key": key}


class RevisionTest(unittest.TestCase):
    def test_extract(self):
        for text in [
            "I have a sailing class rescheduled to TARGET",
            "I got a message that my sailing class was postponed to TARGET",
            "Mara rescheduled the sailing class for TARGET",
        ]:
            with self.subTest(text=text):
                self.assertEqual(describe(text), ("named", "sailing class"))
        self.assertEqual(describe("I rescheduled it for TARGET")[0], "unresolved")
        self.assertEqual(
            describe("I rescheduled both site visits to TARGET")[0], "multiple"
        )
        self.assertTrue(
            anchor("sailing class", "it was postponed", "I booked a sailing class")
        )
        self.assertFalse(
            anchor("sailing class", "it was postponed", "I booked an art class")
        )

    def test_nonchanges(self):
        for s in [
            "Did I reschedule my sailing class to TARGET ?",
            "I never rescheduled the art class to TARGET",
            "I might have rescheduled the art class to TARGET",
            "I will reschedule the art class to TARGET",
            "I rescheduled the art class on TARGET",
            "If I rescheduled my class for TARGET",
        ]:
            r = {
                "uid": 1,
                "scope": "a",
                "turn": 2,
                "year": 0,
                "month": 3,
                "day": 4,
                "window": s,
                "attached": "",
            }
            self.assertFalse(ingest([r])[1])

    def test_typed(self):
        links = []
        for cut, parents, children, scope, grounded, day in product(
            range(1, 7), range(3), range(3), (1, 2), (False, True), (105, 20260105)
        ):
            x = {
                "oldId": 1,
                "newId": 2,
                "oldScope": 1,
                "newScope": scope,
                "oldDay": 20260101,
                "newDay": day,
                "earlier": 1,
                "reported": 2,
                "since": 3,
                "untilTick": 5,
                "cut": cut,
                "grounded": grounded,
                "parents": parents,
                "children": children,
            }
            self.assertEqual(
                linked(x),
                bool(
                    3 <= cut < 5
                    and parents == children == scope == 1
                    and grounded
                    and day > 10000
                ),
            )
            links.append(x)
        offers = []
        for role, explicit, local, attached, standalone, day in product(
            range(6),
            (True, False),
            (True, False),
            (True, False),
            (True, False),
            (105, 20260105),
        ):
            x = {
                "requested": role,
                "explicitChange": explicit,
                "anchor": local,
                "attached": attached,
                "standalone": standalone,
                "day": day,
            }
            k, d = output(x)
            if k:
                self.assertEqual(k, role)
                self.assertEqual(role, 4)
            if d:
                self.assertTrue(attached and day == d and day > 10000)
            offers.append(x)
        verify(links, offers)

    def test_late_and_disputed(self):
        root = Path(os.environ["REVISION_LAB"])
        old = {
            1: plan(1, 1, 20260703),
            2: plan(2, 1, 20260705),
            3: plan(3, 1, 20260701, scope=2),
        }
        new = {4: plan(4, 2, 20260710), 5: plan(5, 3, 20260711), 6: plan(6, 3, 712)}
        checks = []
        with DB(root / "ledgerprobe", root / "late.log") as db:
            setup(db, old, new)

            def read(cut):
                return snapshot(db, cut, checks)

            self.assertEqual(read(1)[1], {})
            self.assertEqual(read(2)[1], {4: (20260710, 1, 2)})
            self.assertFalse(attach(db, old, new, 4, 1, 2, 1))
            self.assertFalse(attach(db, old, new, 4, 3, 3, 1, cited=True))
            self.assertTrue(attach(db, old, new, 4, 1, 3, 1, cited=True))
            self.assertEqual(read(2)[2], {})
            self.assertEqual(read(3)[2], {4: 1})
            self.assertTrue(attach(db, old, new, 4, 2, 4, 2, cited=True))
            self.assertEqual(read(4)[2], {})
            withdraw(db, 2, 5)
            self.assertEqual(read(5)[2], {4: 1})
            self.assertTrue(attach(db, old, new, 5, 1, 6, 3, cited=True))
            self.assertEqual(read(6)[2], {})
            withdraw(db, 3, 7)
            self.assertTrue(attach(db, old, new, 6, 2, 7, 4, cited=True))
            self.assertEqual(read(7)[2], {4: 1})
            self.assertEqual(read(7)[0][1], (20260703, 1, 1))
            self.assertEqual(read(7)[1][6][0], 712)
            self.assertEqual(read(4)[2], {})
            self.assertEqual(read(3)[2], {4: 1})
        verify(checks, [])

    def test_identifier(self):
        root = Path(os.environ["REVISION_LAB"])
        old = {1: plan(1, 1, 20260201, key="A"), 2: plan(2, 1, 20260202, key="B")}
        new = {3: plan(3, 3, 20260206, key="A")}
        with DB(root / "ledgerprobe", root / "key.log") as db:
            setup(db, old, new)
            self.assertFalse(attach(db, old, new, 3, 2, 4, 9, cited=True))
            self.assertEqual(by_identifier(db, old, new), 1)
            checks = []
            self.assertEqual(snapshot(db, 3, checks)[2], {3: 1})
        verify(checks, [])
