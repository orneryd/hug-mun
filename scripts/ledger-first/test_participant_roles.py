"""Synthetic role and relationship controls. No benchmark references."""

import unittest
from itertools import product

from participant_roles import Relation as R
from participant_roles import Role as K
from participant_roles import (
    extract,
    key,
    pair,
    relation,
    report_roles,
    request,
    revision,
    verify,
)

ROLE_CASES = [
    ("Mara hosted the show on TARGET", [("mara", K.HOST, 1)]),
    ("Mara organized the show on TARGET", [("mara", K.ORGANIZER, 1)]),
    ("Mara scheduled the show on TARGET", [("mara", K.SCHEDULER, 1)]),
    ("Mara attended the show on TARGET", [("mara", K.ATTENDEE, 1)]),
    ("Mara intends to attend the show on TARGET", [("mara", K.ATTENDEE, 2)]),
    ("I’m planning to attend a show on TARGET", [("i", K.ATTENDEE, 2)]),
    (
        "I hosted the show and Ada attended it on TARGET",
        [("i", K.HOST, 1), ("ada", K.ATTENDEE, 1)],
    ),
    ("Mara was invited to the show on TARGET", [("mara", K.INVITEE, 1)]),
    ("Mara's show on TARGET", [("mara", K.ASSOCIATED, 1)]),
    (
        "Mara reported that Ada attended the show on TARGET",
        [("mara", K.REPORTER, 1), ("ada", K.ATTENDEE, 1)],
    ),
    ("Mara never attended the show on TARGET", []),
    ("Mara might have attended the show on TARGET", []),
    ("Did Mara attend on TARGET ?", []),
    ("She attended the show on TARGET", []),
    ("The show was organized by Ada on TARGET", [("ada", K.ORGANIZER, 1)]),
    ("I was invited but never attended on TARGET", []),
    ("Mara attended a play and Ada hosted a concert on TARGET", [("ada", K.HOST, 1)]),
    ("Mara will host the show on TARGET", [("mara", K.HOST, 2)]),
]
BASE = "Ada will host booking B12 on TARGET"
PAIRS = [
    ("Mara will attend booking B12 on TARGET", 20260502, 4, 2, R.COMPATIBLE),
    ("Mara reported booking B12 on TARGET", 20260502, 4, 2, R.COMPATIBLE),
    ("Ada rescheduled booking B12 to TARGET", 20260509, 4, 2, R.RESCHEDULED),
    ("Ada rescheduled booking B12 to TARGET", 20260509, 4, 1, R.CONFLICT),
    ("Ada will reschedule booking B12 to TARGET", 20260509, 4, 2, R.CONFLICT),
    ("Mara will attend booking B12 on TARGET", 20260509, 4, 2, R.CONFLICT),
    ("Mara will attend booking B13 on TARGET", 20260502, 4, 2, R.SEPARATE),
    ("Ada rescheduled booking B13 to TARGET", 20260509, 4, 2, R.SEPARATE),
    ("Mara attended booking B12 on TARGET", 20260509, 1, 2, R.UNKNOWN),
    ("Ada will host a show on TARGET", 20260509, 4, 2, R.UNKNOWN),
    ("Ada rescheduled booking B12 to TARGET", 509, 4, 2, R.UNKNOWN),
    ("Ada postponed event B12 to TARGET", 20260509, 4, 2, R.UNKNOWN),
]


def record(text, stamp, role, turn):
    return {
        "scope": 1,
        "key": key(text),
        "revision": revision(text),
        "stamp": stamp,
        "turn": turn,
        "role": role,
    }


class ParticipantTest(unittest.TestCase):
    def test_roles(self):
        for text, expect in ROLE_CASES:
            with self.subTest(text=text):
                self.assertEqual(extract(text), sorted(expect))

    def test_requests(self):
        self.assertEqual(request("when i attended the show"), ("i", K.ATTENDEE))
        self.assertEqual(request("when mara will host the show"), ("mara", K.HOST))
        self.assertIsNone(request("the show at the hall"))
        self.assertIsNone(request("Mara’s show"))

    def test_sightings(self):
        self.assertEqual(
            report_roles("I saw a bus", "w", False), [("w", 1, 1), ("w", 8, 1)]
        )
        self.assertEqual(
            report_roles("I saw a bus", "w", True), [("w", 1, 1), ("w", 9, 1)]
        )
        self.assertEqual(report_roles("I did not see it", "w", False), [("w", 1, 1)])

    def test_pairs(self):
        left = record(BASE, 20260502, 4, 1)
        for text, stamp, role, turn, expected in PAIRS:
            with self.subTest(text=text):
                right = record(text, stamp, role, turn)
                self.assertEqual(relation(pair(left, right)), expected)
                self.assertEqual(relation(pair(left, right | {"scope": 2})), R.UNKNOWN)

    def test_lean(self):
        edges = [
            {
                "actor": actor,
                "role": k,
                "mode": mode,
                "wanted": wanted,
                "who": 1,
                "actual": actual,
            }
            for actor, k, mode, wanted, actual in product(
                (1, 2), K, (1, 2), K, (False, True)
            )
        ]
        left = record(BASE, 20260502, 4, 1)
        pairs = [
            pair(left, record(text, stamp, role, turn))
            for text, stamp, role, turn, _ in PAIRS
        ]
        verify(edges, pairs)

    def test_passive_intent(self):
        self.assertEqual(
            extract("The show will be hosted by Mara on TARGET"), [("mara", K.HOST, 2)]
        )
        self.assertEqual(
            extract("Ada plans to attend the show on TARGET"), [("ada", K.ATTENDEE, 2)]
        )

    def test_current_query(self):
        from participant_trial import disputed

        a = record(BASE, 20260502, 4, 1) | {"uid": 1}
        b = record("Ada rescheduled booking B12 to TARGET", 20260509, 4, 2) | {"uid": 2}
        self.assertEqual(disputed([a, b], "current booking"), {1})
        self.assertEqual(disputed([a, b], "the booking"), {1, 2})
        self.assertEqual(
            disputed([a, b | {"revision": False}], "current booking"), {1, 2}
        )

    def test_multiple_sources(self):
        from participant_sensitivity import explicit
        from participant_trial import allows

        claims = [
            "Mara organized booking Q8 on TARGET",
            "Leo intends to attend booking Q8 on TARGET",
            "Tess reported booking Q8 on TARGET",
        ]
        ids = {"mara": 1, "leo": 2, "tess": 3}
        edges = [
            (ids[name], k, mode) for text in claims for name, k, mode in extract(text)
        ]
        checks = []
        self.assertTrue(allows(edges, (1, K.ORGANIZER), True, checks))
        self.assertTrue(allows(edges, (2, K.ATTENDEE), False, checks))
        self.assertTrue(allows(edges, (3, K.REPORTER), True, checks))
        for person in ids.values():
            self.assertFalse(allows(edges, (person, K.ATTENDEE), True, checks))
        verify(checks, [])
        self.assertIsNone(explicit("my exhibition schedule"))
        self.assertEqual(explicit("when I first scheduled a ride"), ("i", K.SCHEDULER))

    def test_consistent_booking(self):
        from participant_sensitivity import descriptor

        a = record("Al will host event S8 on TARGET", 20260601, 4, 1)
        b = record("Bea plans to attend event S8 on TARGET", 20260601, 4, 2)
        self.assertEqual(relation(pair(a, b)), R.COMPATIBLE)
        self.assertEqual(relation(pair(a, b | {"stamp": 20260602})), R.CONFLICT)
        self.assertIsNone(descriptor("I will attend on TARGET"))
        self.assertEqual(
            descriptor("I will host a paint class at Hill Hall on TARGET"),
            descriptor("I will attend a paint class at Hill Hall on TARGET"),
        )
