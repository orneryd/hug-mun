"""Synthetic checks of attachment and provenance. No inference or labels."""

import json
import unittest
from copy import deepcopy
from itertools import product

from attach_infer import contexts
from group_dispatch import TOKENS
from reconstruct_luna import decode, packet
from reconstruct_rules import claim, isolate, judge, states, verify


class Reconstruction(unittest.TestCase):
    def test_claim(self):
        ws = ["I", "paid", "on", "TARGET"]
        row = [1, 1, 1, 2, 0, 3, 0]
        x, valid = next(judge(ws, [row], 0))
        self.assertTrue(valid)
        self.assertEqual(states(x), [True, True, False])
        self.assertEqual(states(x | {"aliasHint": 9}), states(x))
        cases = []
        for role, owner, actor, year, relay in product(
            range(9), (0, 1, 2), (0, 1, 2), (0, 2026), (False, True)
        ):
            c = x | {
                "role": role,
                "owner": owner,
                "actor": actor,
                "year": year,
                "relay": relay,
            }
            possible = (
                owner == 1
                and not relay
                and (role in {2, 3} or (role == 1 and actor == 1))
            )
            self.assertEqual(
                states(c),
                [possible, possible and role == 1, possible and role == 1 and year > 0],
            )
            cases.append(c)
        verify(cases)

    def test_two(self):
        ws = TOKENS.findall("I paid on TARGET and Mara collected it on OTHER.")
        code = [[1, 1, 1, 2, 0, 3, 0], [1, 1, 6, 7, 8, 9, 0]]
        copy = deepcopy(code)
        self.assertFalse(any(states(c)[0] for c, _ in judge(ws, code, 2026)))
        a, b = isolate(ws, code)
        self.assertEqual(a, ws[:4])
        self.assertEqual([states(c)[1] for c, _ in judge(a, b, 2026)], [True, False])
        self.assertEqual(code, copy)
        for text in (
            "I paid on TARGET or OTHER.",
            "I paid on TARGET and not on OTHER.",
            "I paid on TARGET and OTHER.",
        ):
            words = TOKENS.findall(text)
            self.assertEqual(isolate(words, code)[0], words)

    def test_negative(self):
        for text in (
            "I never paid on TARGET",
            "I might have paid on TARGET",
            "Did I pay on TARGET ?",
            "I am relaying r04 . I paid on TARGET",
            "I paid after TARGET",
            "I will pay on TARGET",
        ):
            words = text.split()
            row = [1, 1, 1, len(words) - 2, 0, len(words) - 1, 0]
            self.assertFalse(states(next(judge(words, [row], 2026))[0])[0], text)
        ws = ["I", "paid", "on", "TARGET"]
        for bad in (
            [1, 0, 1, 2, 0, 3, 0],
            [1, 1, 1, 2, 0, 1, 0],
            [1, 1, 2, 2, 0, 3, 0],
        ):
            self.assertFalse(states(next(judge(ws, [bad], 2026))[0])[0])

    def test_provenance(self):
        raw = "I moved on March 1. I paid on March 8, 2024."
        stamp, ws = list(contexts(raw))[1]
        pos = ws.index("paid") + 1
        c, _ = next(judge(ws, [[1, 1, pos - 1, pos, 0, pos + 1, 0]], 2024))
        x = claim(("beam", "A", 3, *stamp), ws, c, raw)
        self.assertTrue(states(c)[2])
        self.assertEqual(x["quote"], "I paid on March 8, 2024.")
        self.assertEqual((x["year"], x["month"], x["day"]), (2024, 3, 8))

    def test_output(self):
        ws = ["I", "paid", "on", "TARGET"]
        item = {
            "actor": "1:I",
            "action": "2:paid",
            "role": "observed",
            "cue": "3:on",
            "owns": True,
            "object": "0",
            "alias": "0",
        }
        self.assertEqual(
            decode(ws, json.dumps({"a": item, "b": item}))[0], [1, 1, 1, 2, 0, 3, 0]
        )
        self.assertNotIn(
            "4:TARGET", packet(ws)["text"]["format"]["schema"]["$defs"]["token"]["enum"]
        )
        with self.assertRaises(AssertionError):
            decode(ws, json.dumps({"a": item, "b": item | {"actor": "2:Jane"}}))
