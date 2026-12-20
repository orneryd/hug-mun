"""Controls independent of the reference data."""

import unittest

from repeated_events import agreement, event, pack, reorder, select
from repeated_score import support
from repeated_search import shortlist


def frame(text, sole=True):
    return event(
        (["@speaker", "return", "bike", [], [], False, True], "birch", sole, text)
    )


class Repeated(unittest.TestCase):
    def test_partial(self):
        q = frame("I returned it on February 1.")
        a = frame("I returned it on 2025-02-01.")
        b = frame("I returned it on 2024-02-01.")
        self.assertEqual(q[5], [0, 2, 1, ""])
        self.assertEqual(select([q], [[a], [b]], True, []), 0)
        self.assertEqual(select([b], [[a], [b]], True, []), 2)
        self.assertEqual(select([a], [[q], [a]], True, []), 2)
        self.assertEqual(agreement(a, b, True, []), 0)
        self.assertEqual(agreement(a, a, False, []), 0)

    def test_boundary(self):
        q = frame("I returned it on February 1.")
        for text in (
            "I must return it by February 1.",
            "It was due February 1.",
            "I returned it on February 31.",
        ):
            self.assertEqual(agreement(q, frame(text), True, []), 0)
        self.assertEqual(
            frame("I returned it and left on February 1.", False)[5], [0, 0, 0, ""]
        )

    def test_stable(self):
        group = [[1, 1], [4, 0], [9, 2]]
        self.assertEqual(reorder(group, 0), group)
        self.assertEqual(reorder(group, 3), [group[2], *group[:2]])
        self.assertEqual(select([], [], True, []), 0)

    def test_same_turn(self):
        scores = {(1, 1): (2, 0), (1, 0): (2, 0), (2, 0): (1.5, 1)}
        rows = shortlist(scores, {1})
        self.assertEqual(rows["turns"], [[1, 0]])
        self.assertEqual(rows["all"], [[2, 0], [1, 0]])
        self.assertEqual(rows["words"], [[1, 0], [2, 0]])

    def test_cost(self):
        bank = {"u1": [(1, 3, "ab")], "u2": [(1, 4, "xyz")]}
        rows = [[[1, 0], [2, 0]], [[1, 0]]]
        cost = len("[u1@1:3] ab\n")
        self.assertEqual(pack(bank, rows, 2, cost), ([[[1, 0]], [[1, 0]]], cost, 1))
        self.assertEqual(pack(bank, rows, 1)[2], 1)
        self.assertEqual(pack(bank, rows, 2, cost - 1), ([[], []], 0, 0))

    def test_multi_source(self):
        bank = {"u1": [(0, 7, "red hat")], "u2": [(0, 7, "red hat")]}
        terms = {"red", "hat"}
        refs = [{"u1", "u2"}]
        self.assertEqual(support(terms, terms, refs, bank, True), 1)
        self.assertEqual(support(terms, terms, refs, bank, picks=[[1, 0]]), 0)
        self.assertEqual(support(terms, {"hat"}, refs, bank, True), 0)

    def test_visible_turns(self):
        from repeated_pack import MORE, trial
        from selective_open import render

        bank = {f"u{i}": [(0, 200, "bike " * 40)] for i in range(384)}
        for mode, (rows, cost) in trial(
            bank, list(bank), ["bike"], ("whole", "mixed", *MORE)
        ).items():
            actual, shown = render(bank, rows, set())
            self.assertEqual(actual, cost)
            self.assertLessEqual(cost, 16000)
            if mode == "whole":
                self.assertLess(len(shown), 384)
            else:
                self.assertEqual(set(bank), set(shown))

    def test_reference_parts(self):
        from repeated_content import reference, words

        self.assertEqual(reference(["LLM response should state: bike"]), {"bike"})
        self.assertEqual(
            words({"u1": [(0, 4, "bike")], "u2": [(0, 3, "car")]}, {"u2"}), {"car"}
        )
