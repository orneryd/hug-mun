"""Boundary, authorization-by-source and mock alignment controls."""

import unittest
from itertools import permutations

from line_evidence import parts, phrase, render
from line_evidence_audit import maximum, menu, words
from line_evidence_judge import ALPHABET, prompt, shuffle
from line_evidence_parse import BLOCK
from line_evidence_reports import anchor, retain_tag
from line_evidence_score import mapping


class Evidence(unittest.TestCase):
    def test_edges(self):
        self.assertEqual(parts("", [0]), [(0, 0)])
        source = "Sasha arrived. She left."
        for bad in (
            [1, len(source)],
            [0, 1],
            [0, 1, 1, len(source)],
            [0, 2, 1, len(source)],
        ):
            with self.assertRaises(AssertionError):
                parts(source, bad)
        self.assertEqual(parts(source, [0, 15, len(source)]), [(0, 15), (15, 24)])

    def test_quote(self):
        src = "A mountain bike arrived"
        self.assertEqual(phrase("The bike arrived", src, [[0, 15, "nsubj"]]), (0, 15))
        self.assertEqual(
            phrase("A mountain bike arrived", src, [[0, 15, "nsubj"]]), (0, 0)
        )
        self.assertEqual(phrase("It arrived", src, [[0, 15, "nsubj"]]), (0, 0))
        self.assertEqual(
            phrase("The bike arrived", src, [[-1, 15, "nsubj"], [0, 500, "dobj"]]),
            (0, 0),
        )
        self.assertEqual(
            render(["She arrived."], "Mara"),
            ["Possible topic from source “Mara” — She arrived."],
        )

    def test_control(self):
        for s in (
            "She's unsure?",
            "Ava did not run",
            "She may pay",
            "He never arrived",
            "I will go",
            "If she plans to leave",
        ):
            self.assertRegex(s, BLOCK)

    def test_dispatch(self):
        places = {"Old Mill": "A", "Hill": "B"}
        self.assertEqual(anchor(["At 9:05 by Hill.", "Then Old Mill"], "A", places), "")
        self.assertEqual(
            anchor(["At 9:05 by Hill.", "Then Old Mill"], "B", places),
            "At 9:05 by Hill.",
        )
        self.assertEqual(anchor(["At 9:05 by Hill.", "9:10 Hill"], "B", places), "")
        self.assertEqual(
            anchor(["Two minutes ago at Hill."], "B", places),
            "Two minutes ago at Hill.",
        )
        self.assertEqual(retain_tag("Plate Q7M99", "Q7???"), "?????")
        self.assertEqual(retain_tag("Starts Q7", "Q7???"), "Q7???")

    def test_shuffled(self):
        name = "trial"
        ref = shuffle(name, 3, "target")
        order = shuffle(name, 3, "answer")
        for indices in permutations(range(3)):
            code = "".join(ALPHABET[order.index(indices[j])] for j in ref)
            matched, dups = mapping(name, 3, 3, code)
            self.assertEqual(matched, {k: j for j, k in enumerate(indices)})
            self.assertEqual(dups, 0)
        self.assertEqual(mapping(name, 3, 3, "AAA"), ({order[0]: ref[0]}, 2))
        self.assertEqual(mapping(name, 3, 3, "---"), ({}, 0))
        self.assertEqual(mapping(name, 3, 3, "invalid"), ({}, 0))
        with self.assertRaises(ValueError):
            mapping(name, 3, 3, "AACZ")
        with self.assertRaises(AssertionError):
            mapping(name, 3, 3, "AAZ")

    def test_limits(self):
        q = prompt("trial", ["c", "d"], ["p", "q", "r"])
        self.assertEqual(q["grammar"], "root ::= [ABC-]{2}")
        self.assertNotIn("trial", q["messages"][1]["content"])
        with self.assertRaises(AssertionError):
            prompt("trial", ["x" * 16000], ["p"])
        with self.assertRaises(AssertionError):
            prompt("trial", ["a"], ["p"] * 53)

    def test_audit(self):
        self.assertEqual(maximum([[1, 2], [1], [2, 3]]), 3)
        self.assertEqual(maximum([[1], [1], []]), 1)
        self.assertEqual(maximum([]), 0)
        requested = words("LLM response should mention: mountain bike repair")
        self.assertEqual(requested, words("Mountain bike repair"))
        opts = [words("bike"), words("bike repair"), words("repair mountain bike")]
        self.assertEqual(menu(requested, opts, 50), [1, 2])
        self.assertEqual(menu(requested, opts, 75), [2])
