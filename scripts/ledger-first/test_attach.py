import unittest
from itertools import product

from attach_guard import EMPTY, candidate, keep, pick
from attach_infer import contexts
from attach_score import compatible, gap, reference
from attach_select import ANCHOR, choices, compact, decode, request
from neighbor_trial import proof


class Attachment(unittest.TestCase):
    def test_two_actions(self):
        text = "Mara arrived on May 7, 2026. I paid on May 8."
        (first, a), (second, b) = contexts(text)
        self.assertEqual(text[first[0] : first[1]], "May 7, 2026")
        self.assertEqual(first[2:], (5, 7, 2026))
        self.assertEqual(second[2:], (5, 8, 0))
        self.assertEqual(
            a, ["Mara", "arrived", "on", "TARGET", ".", "I", "paid", "on", "OTHER", "."]
        )
        self.assertEqual(
            b, ["Mara", "arrived", "on", "OTHER", ".", "I", "paid", "on", "TARGET", "."]
        )
        self.assertEqual(decode(b, "O|6|7|0"), ("O", "I", "paid", []))
        self.assertEqual(compact(*decode(a, "O|1|2|0")), "O Mara arrived")

    def test_reject(self):
        words = ["I", "sent", "the", "parcel", "on", "TARGET"]
        for code in (
            "O|1|2|4\nP|1|2|4",
            "O|1|sent|4",
            "N|1|2|4",
            "U|1|2|4",
            "O|1|0|4",
            "O|1|6|4",
            "O|1|99|4",
        ):
            self.assertEqual(compact(*decode(words, code)), "")
        self.assertEqual(
            compact(*decode(words, "P|7|2|2,4,4,6,100")), "P ? sent parcel"
        )
        self.assertTrue(ANCHOR.search("with a Time Anchor of "))
        self.assertFalse(ANCHOR.search("I paid on "))

    def test_date(self):
        self.assertEqual(
            reference({"time_points": ["May 7: visit", "2025-05-09: paid"]}),
            [[0, 5, 7], [2025, 5, 9]],
        )
        self.assertEqual(
            reference({"time_points": ["May 7 or May 8", "tomorrow"]}), [None, None]
        )
        self.assertFalse(compatible([2025, 5, 7], [2026, 5, 7]))
        self.assertTrue(compatible([0, 5, 7], [2026, 5, 7]))
        self.assertIsNone(gap([0, 5, 7], [2026, 5, 7]))
        self.assertEqual(gap([2024, 2, 28], [2024, 3, 1]), 2)

    def test_budget(self):
        r = {"uid": 42, "window": "x" * 180, "attached": "D ? repair"}
        a, b = choices([[r] * 100, [r] * 100])
        self.assertLess(len(a), 100)
        for mode in ("window", "attached"):
            both, ids = request(["left", "right"], [a, b], mode)
            self.assertLessEqual(len(both["input"]), 16000)
            self.assertEqual(ids[0], request(["left"], [a], mode)[1][0])
        self.assertEqual(
            pick([["h", [[12], [19]]]], {"h": "1|2"}), [(12, [12]), (0, [19])]
        )
        self.assertEqual(
            pick([["h", [[12], [19]]]], {"h": "1"}), [(0, [12]), (0, [19])]
        )
        self.assertEqual(pick([], {}), [(0, []), (0, [])])

    def test_pair(self):
        q = {"scope": "a", "ranked": [5], "structured": True, "offered": [4, 8]}
        x = EMPTY | {
            "uid": 4,
            "scope": "a",
            "turn": 5,
            "visible": True,
            "kind": "P",
            "action": "pay",
            "month": 2,
            "day": 28,
        }
        y = x | {"uid": 8, "kind": "O", "action": "arrived", "year": 2025}
        self.assertEqual(keep(q, x, candidate(q, x)), [0, ["", []]])
        self.assertEqual(keep(q, x, candidate(q, y)), [4, ["P", [0, 2, 28]]])
        self.assertEqual(keep(q, y, candidate(q, x)), [8, ["O", [2025, 2, 28]]])

    def test_parity(self):
        cases = []
        for structured, visible, same, rank, offered, role, action, rival in product(
            [True, False],
            [True, False],
            [True, False],
            [True, False],
            [True, False],
            ["O", "P", "D", "N", "U", "invalid"],
            ["paid", ""],
            [0, 4, 7],
        ):
            q = {
                "scope": "a",
                "ranked": [5] if rank else [3],
                "structured": structured,
                "offered": [4] if offered else [7],
            }
            m = EMPTY | {
                "uid": 4,
                "scope": "a" if same else "b",
                "turn": 5,
                "visible": visible,
                "kind": role,
                "action": action,
                "month": 11,
                "day": 3,
            }
            cases.append({"q": q, "m": m, "rival": rival})
        self.assertEqual(len(cases), 1152)
        self.assertEqual(proof("DateAttachment", cases), [keep(**x) for x in cases])
