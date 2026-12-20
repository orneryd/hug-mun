"""Counterexamples to promoting the wrong time or location."""

import unittest

from claim_links import check, link, question, valid, verify
from claim_links_fragments import filter_pieces
from claim_links_reports import plate, policy
from contradiction import canon


def example(sentence, role="occurred", action="repaired", **change):
    ws = sentence.split()
    i = ws.index(action) + 1
    c = {
        "lo": 1,
        "hi": len(ws),
        "action": i,
        "predicate": i,
        "cue": ws.index("TARGET"),
        "role": role,
        "state": "stated",
    }
    return link(ws, c | change, canon(action))


class Claims(unittest.TestCase):
    def test_cues(self):
        sentence = "Mara repaired the bike on TARGET"
        self.assertTrue(valid(example(sentence)))
        self.assertFalse(valid(example(sentence, cue=4)))
        self.assertFalse(
            valid(example("Mara repaired the bike and collected the ticket on TARGET"))
        )
        self.assertFalse(valid(example("Mara repaired the bike by TARGET")))
        self.assertTrue(
            valid(example("Mara must repair the bike by TARGET", "due", "repair"))
        )
        self.assertTrue(
            valid(
                example(
                    "Mara scheduled the repair for TARGET",
                    "scheduled",
                    "repair",
                    predicate=2,
                )
            )
        )
        self.assertFalse(
            valid(example("Mara planned the repair on TARGET", "occurred", "planned"))
        )
        self.assertFalse(valid(example("Did Mara say she repaired it on TARGET ?")))
        for extra in (
            "if possible",
            "unless cancelled",
            "or OTHER",
            "subject to approval",
        ):
            self.assertFalse(valid(example(sentence + " " + extra)))
        for state in ("denied", "conditional", "uncertain", "question"):
            self.assertFalse(valid(example(sentence, state=state)))

    def test_question(self):
        w = ["When", "was", "the", "bike", "repair", "due"]
        q = {"lo": 1, "hi": 6, "action": 5, "cue": 6, "predicate": 6, "role": "due"}
        self.assertEqual(question(w, q, "repair"), 4)
        self.assertFalse(question(w, q | {"role": "occurred"}, "repair"))
        self.assertFalse(question(w, q, "sell"))

    def test_gate(self):
        e = example("Mara repaired a bicycle on TARGET")
        due = example("Mara must repair a bicycle by TARGET", "due", "repair")
        g = {
            "prior": False,
            "safe": True,
            "identity": True,
            "unique": True,
            "full": True,
            "oldRole": 0,
            "asked": 1,
            "proposed": 4,
            "sourcePass": True,
            "questionPass": True,
            "links": [e, due],
        }
        cases = [
            g,
            g | {"prior": True},
            g | {"asked": 0},
            g | {"oldRole": 4},
            g | {"links": [e, e]},
            g | {"links": [due]},
            g | {"sourcePass": False},
            g | {"oldRole": 4, "asked": 0, "links": [], "sourcePass": False},
        ]
        cases.extend(g | {k: False} for k in ("identity", "safe", "unique", "full"))
        self.assertEqual(
            [check(x)[1] for x in cases],
            [True, False, True, False, False, False, False, True] + [False] * 4,
        )
        self.assertEqual(check(cases[1])[:3], [1, False, True])
        self.assertEqual(check(cases[2])[:3], [4, True, True])
        verify(cases, [])

    def test_plate_words(self):
        words = ["At", "Blue", "Gate", "the", "plate", "ends", "in", "1"]
        c = {
            "lo": 2,
            "hi": 3,
            "toLo": 0,
            "toHi": 0,
            "first": {"token": 3, "start": 2, "clear": True},
            "second": {"token": 8, "start": 5, "clear": True},
            "relay": False,
        }
        tests = []
        self.assertEqual(plate(words, c), "?????")
        for token in ("Gate", "GATE", "with"):
            words[2] = token
            self.assertEqual(
                plate(words, filter_pieces(words, c, "?????", tests)), "????1"
            )
        self.assertEqual(plate(words, filter_pieces(words, c, "????2", tests)), "?????")

    def test_sighting(self):
        ws = ["At", "North", "toward", "South", "I", "saw", "B9", "ending", "7"]
        data = {
            "lo": 2,
            "hi": 2,
            "toLo": 4,
            "toHi": 4,
            "siteCertain": True,
            "relay": False,
            "first": {"start": 1, "token": 7, "clear": True},
            "second": {"start": 5, "token": 9, "clear": False},
        }
        checks = []

        def run(c):
            return policy(ws, c, {"north": "N", "south": "S"}, "Z???4", "X", checks)

        self.assertEqual(
            run(data)[1:], [("fresh", "B9???", "N"), ("supplement", "Z9??4", "X")]
        )
        self.assertFalse(run(data | {"lo": 4, "hi": 4})[1][2])
        self.assertEqual(run(data | {"relay": True})[1][1:], ("?????", ""))
        verify([], checks)


if __name__ == "__main__":
    unittest.main()
