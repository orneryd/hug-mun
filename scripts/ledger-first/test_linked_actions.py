"""Synthetic contrasts, independent of the study labels."""

import json
import unittest

from linked_actions import choose, eligible, extract, features, verify
from linked_trial import hints, locate, ordered_pair, scores
from question_audit import valid
from whole_question import decode, numbered


def clause(s):
    return extract({"uid": 2, "turn": 1, "window": s}, 7)


class Actions(unittest.TestCase):
    def test_links(self):
        for text, pair in (
            ("I prepared for my first test on TARGET", ("prepare", "test")),
            ("I booked my first appointment for TARGET", ("book", "appointment")),
        ):
            (a, b), links = clause(text)
            self.assertEqual((a["kind"], b["kind"]), pair)
            self.assertTrue(ordered_pair(text, pair))
            self.assertFalse(ordered_pair(text, pair[::-1]))
            self.assertEqual(links, [(a["key"], b["key"])])
            self.assertEqual(
                (a["direct"], b["direct"], a["owner"], b["owner"], b["ordinal"]),
                (0, 0, 0, b["key"], 1),
            )

    def test_direct(self):
        for text, want in (
            ("I completed the draft on TARGET", 2),
            ("I paid on TARGET", 1),
        ):
            (x,), links = clause(text)
            self.assertEqual(
                (x["direct"], x["owner"], x["role"], links), (1, x["key"], want, [])
            )
        for text in (
            "I never paid on TARGET",
            "If I paid on TARGET",
            "Did I pay on TARGET",
            "I paid by TARGET",
            "I paid for TARGET",
            "I paid and met on TARGET",
        ):
            group, _ = clause(text)
            self.assertTrue(group)
            self.assertFalse(any(x["direct"] for x in group))

    def test_scope_and_ownership(self):
        x = {
            "scope": 7,
            "queryScope": 7,
            "key": 2002,
            "dateOwner": 2002,
            "role": 2,
            "wantedRole": 2,
            "ordinal": 1,
            "wantedOrdinal": 1,
            "source": True,
            "certain": True,
            "consistent": True,
            "direct": True,
        }
        bad = {
            "queryScope": 8,
            "dateOwner": 2006,
            "wantedRole": 3,
            "wantedOrdinal": 2,
            "source": False,
            "certain": False,
            "consistent": False,
            "direct": False,
        }
        checks = [x, x | {"wantedOrdinal": 0}, *(x | {k: v} for k, v in bad.items())]
        self.assertEqual(list(map(eligible, checks)), [True, True] + [False] * len(bad))
        picks = [
            {"existing": k, "keys": ids} for k in (0, 8) for ids in ([], [9], [9, 10])
        ]
        self.assertEqual(list(map(choose, picks)), [0, 9, 0, 8, 8, 8])
        verify(checks, picks)

    def test_references(self):
        words = ["Mara", "left", "before", "her", "first", "test"]
        answer = {
            "p4": "1:Mara",
            "a": {
                "lo": "1:Mara",
                "hi": "2:left",
                "action": "2:left",
                "ordinal": "0",
                "actor": "1:Mara",
                "role": "occurrence",
            },
            "b": {
                "lo": "4:her",
                "hi": "6:test",
                "action": "6:test",
                "ordinal": "5:first",
                "actor": "4:her",
                "role": "schedule",
            },
        }
        data = decode(words, numbered(words, json.dumps(answer)))
        self.assertEqual(
            hints(words, "her first test", data), (features("test"), features("Mara"))
        )
        self.assertFalse(valid(data["b"] | {"ordinal": 1}))
        self.assertEqual(locate(words * 2, "her first test"), set())
        with self.assertRaises(ValueError):
            numbered(words, json.dumps(answer | {"p4": "1:Tina"}))
        with self.assertRaises(ValueError):
            decode(words, json.dumps(data | {"p4": 6}))
        records = {1: {"window": "her first test"}, 2: {"window": "Mara first test"}}
        ranks, _, _ = scores(
            "her first test", words, [data, data], [1, 2], records, {}, {}
        )
        self.assertEqual((ranks["initial"], ranks["initial_refs"]), (1, 2))
