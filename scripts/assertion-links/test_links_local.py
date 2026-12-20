import unittest

from offer import offers, pack
from prewrite import encode
from propose import propose
from timeline_axes import keywords


def rows(*texts):
    return [[0, len(text), text, "O", False, []] for text in texts]


class LinkTests(unittest.TestCase):
    def test_actor_filter(self):
        self.assertEqual(
            propose(rows("Mara collected the bicycle.", "Mara arrived later.")),
            [[1, 0, "participant", 0]],
        )
        self.assertFalse(
            propose(rows("Mara collected the bicycle.", "Leah collected the bicycle."))
        )

    def test_clocks(self):
        pair = rows("Mara collected the bicycle.", "She delivered the bicycle.")
        pair[0][5] = [[2025, 3, 1]]
        pair[1][5] = [[2026, 3, 1]]
        self.assertFalse(propose(pair))
        pair[1][5] = []
        pair[1][4] = True
        self.assertEqual(propose(pair), [[1, 0, "term", 1]])
        self.assertFalse(pair[1][5])

    def test_heading_boundary(self):
        links = propose(
            rows("The bicycle is red.", "### Machinery", "The bicycle is broken.")
        )
        self.assertNotIn([2, 0], [p[:2] for p in links])

    def test_provisional_only(self):
        source = rows("Mara collected a bicycle.", "She returned it on Tuesday.")
        self.assertEqual(propose(source), [[1, 0, "reference", 0]])
        self.assertNotIn("Mara", source[1][2])
        self.assertNotIn("Tuesday", source[0][2])

    def test_no_other_report(self):
        bank = {
            "u1": rows("Mara collected the bicycle."),
            "u3": rows("She returned it on Tuesday."),
        }
        result = offers(
            bank,
            {k: propose(r) for k, r in bank.items()},
            [["u1", 0, 0, 4]],
            keywords("bicycle"),
            {},
            {"u1": 1},
        )
        self.assertEqual(result, {})

    def test_atomic_replacement(self):
        bank = {
            "u1": rows("The bike", "She rode it"),
            "u3": rows("Twelve words on an unrelated topic"),
        }
        old = [["u1", 0, 0, 3], ["u3", 0, 0, len(bank["u3"][0][2])]]
        budget = len(encode(bank, old)[0])
        for conserve in (False, True):
            got, kept = pack(
                bank,
                old,
                [("u1", 0, 1)],
                set(),
                {},
                {"u1": 1, "u3": 0},
                budget,
                conserve,
            )
            self.assertEqual(bool(kept), not conserve)
            self.assertEqual(
                got, old if conserve else [["u1", 0, 0, 8], ["u1", 1, 0, 11]]
            )
        self.assertEqual(old[0][-1], 3)

    def test_budget_handle_growth(self):
        bank = {f"u{i}": rows("first subject", "second subject") for i in range(1, 40)}
        start = [[k, 0, 0, 13] for k in bank]
        priority = dict.fromkeys(bank, 1)
        initial = len(encode(bank, start)[0])
        for space in range(130):
            chosen, used = pack(
                bank,
                start,
                [(k, 0, 1) for k in bank],
                set(),
                {},
                priority,
                initial + space,
                True,
            )
            body, view = encode(bank, chosen)
            self.assertLessEqual(len(body), initial + space)
            self.assertEqual(set(view), set(bank))
            self.assertEqual(len(chosen), len(bank) + len(used))
