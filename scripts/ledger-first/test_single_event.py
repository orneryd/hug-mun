import unittest

from bridge_diagnostic import flags, positions
from single_event import children, menus, pick


class SelectionTests(unittest.TestCase):
    def test_literal(self):
        raw = "I paid and she left before the store closed"
        parts = list(children((7, 7 + len(raw), raw)))
        self.assertEqual(
            [x[2] for x in parts], ["I paid", "and she left", "before the store closed"]
        )
        for a, b, s in parts:
            self.assertEqual(raw[a - 7 : b - 7], s)
        self.assertEqual(
            list(children((0, 12, "red and blue"))), [[0, 12, "red and blue"]]
        )

    def test_closed(self):
        items = [[5, 1, 2, "z"], [1, 4, 5, "w"]]
        self.assertEqual(pick(items, "A", "stop"), items[1])
        self.assertEqual(pick(items, "B", "stop"), items[0])
        for c in ("", " ", "C", "X", "AB", "A\n", "a"):
            self.assertIsNone(pick(items, c, "stop"))
        self.assertIsNone(pick(items, "B", "length"))
        self.assertIsNone(pick([], "A", "stop"))

    def test_unbatched(self):
        bank = {1: [(0, 8, "red bike"), (9, 19, "bike wheel")], 2: [(0, 8, "red bike")]}
        rows = list(menus(bank, ["red bike", "bike wheel", "no match"]))
        self.assertEqual([len(x[0]) for x in rows], [2, 1, 0])
        self.assertNotIn("wheel", str(rows[0][1]))
        self.assertEqual(rows[2], ([], None, 0))
        rows = list(menus(bank, ["red bike"] * 160))
        self.assertLessEqual(sum(x[2] for x in rows), 16000)
        self.assertTrue(any(not x[0] for x in rows))

    def test_trace(self):
        self.assertEqual(positions(["a", "b", "c"], ["b", "a"]), [2, 1, 0])
        bank = {"u1": [(0, 8, "red bike")], "u2": [(0, 8, "red bike")]}
        self.assertEqual(
            list(flags([("u1", 0, 0, 3)], bank, [[["u1"]]], ["red bike"])),
            [(1, 1, 0, 0)],
        )
        self.assertEqual(
            list(flags([("u2", 0, 0, 8)], bank, [[["u1"]]], ["red bike"])),
            [(1, 0, 0, 1)],
        )


class EvidenceTests(unittest.TestCase):
    def test_no_borrowing_between_lines(self):
        from single_audit import audit

        red = [1, 0, 8, "red bike"]
        blue = [2, 0, 9, "blue coat"]
        bank = {"u1": [red[1:]], "u2": [blue[1:]]}
        menu = [([red], [red], [], [red]), ([blue], [blue], [blue], [blue])]
        groups = [[["u1"]], [["u2"]]]
        refs = ["red bike", "blue coat"]
        a, b = audit("case", bank, groups, refs, refs, menu)
        self.assertEqual((a["menu"], a["single"], a["picked"]), (1, 0, 0))
        self.assertEqual((b["menu"], b["single"], b["picked"]), (1, 1, 1))
        a, b = audit("case", bank, groups, refs, refs[::-1], menu)
        self.assertEqual((a["graph"], a["menu"], b["menu"]), (1, 0, 0))
        a, b = audit("case", bank, groups, refs, refs[:1] * 2, menu)
        self.assertEqual((a["duplicate"], a["menu"], b["matched"]), (1, "", 0))

    def test_different_turns_required(self):
        from single_audit import evidence

        menu = [[1, 0, 8, "red bike"], [2, 0, 8, "red bike"]]
        self.assertEqual(evidence(menu, [[["u1", "u2"]]], "red bike"), 1)
        self.assertEqual(evidence(menu[:1], [[["u1", "u2"]]], "red bike"), 0)


class UserVisibilityTests(unittest.TestCase):
    def test_prefixes_and_replies(self):
        from arms import pack_events, segment

        from single_first import visible

        txt = "red bicycle " + "z" * 810 + " blue boots"
        docs = {"u1": (1, "", txt, "green helmet")}
        evidence = pack_events({"u1": segment(docs["u1"])}, ["u1"])
        bank = {"u1": [(0, len(txt), txt)]}
        full, shown = visible({"ranks": ["u1"], "evidence": evidence}, docs, bank)
        self.assertIn("green helmet", evidence)
        self.assertIn("blue", full["u1"][0])
        self.assertIn("red", shown["u1"][0])
        self.assertTrue({"green", "blue", "report"}.isdisjoint(shown["u1"][0]))

    def test_no_reply_or_later_turn(self):
        from arms import pack_events, segment

        from single_first import visible

        docs = {f"u{i}": (i, "", "bike " + ("z" * 785), "r" * 270) for i in range(30)}
        ranks = list(docs)
        evidence = pack_events({k: segment(d) for k, d in docs.items()}, ranks)
        bank = {k: [(0, 4, "bike")] for k in docs}
        full, shown = visible({"ranks": ranks, "evidence": evidence}, docs, bank)
        self.assertNotIn("u29", full)
        self.assertNotIn("u29", shown)
        self.assertEqual(len(full), evidence.count("] User:"))
