"""Exercise the compiled multi-label admission policy, independent of BEAM."""

import itertools
import unittest

from dual_graph import gate
from relation_graph import BEFORE, CAUSE, CO, RESULT, candidate, project
from relation_read import variants
from test_dual import proposal


def example(left, right):
    pos = len(left) + 1
    return proposal(
        left={"text": left, "stop": len(left)},
        right={"text": right, "start": pos, "stop": pos + len(right)},
        id="case",
        matched=True,
    )


class RelationTest(unittest.TestCase):
    def test_controls(self):
        cases = [
            ("I practiced longer.", "My scores increased.", [CO]),
            ("I sent the file.", "Then I closed the laptop.", [CO, BEFORE]),
            ("I tried a repair.", "But it failed.", [CO, RESULT]),
            ("I tried a repair.", "But nothing changed.", [CO, RESULT]),
            ("I replaced the seal.", "It partially worked.", [CO, RESULT]),
            ("I tried a repair.", "Then it succeeded.", [CO, BEFORE, RESULT]),
            ("I reset the device,", "which caused the screen to dim.", [CAUSE, CO]),
            ("I reset the device.", "This led to a reboot.", [CAUSE, CO]),
            ("I reset the device.", "The screen dimmed.", [CO]),
            ("I reset the device.", "This did not cause the outage.", [CO]),
            ("I reset the device.", "Maybe this caused the failure.", [CO]),
            ("I reset the device.", "Before that I charged it.", [CO]),
            ("I reset the device.", "It worked but failed.", [CO]),
            ("I reset the device.", "Then it might have worked.", [CO]),
            ("I tried to repair it.", "It didn't work.", [CO, RESULT]),
            ("I changed a setting.", "To restore access.", [CO]),
        ]
        with gate("relations") as apply:
            actual = apply([candidate(example(a, b)) for a, b, _ in cases])
        self.assertEqual(actual, [z for _, _, z in cases])

    def test_non_implication(self):
        rows = []
        expected = []
        for sequence, cause, fail, happened, claim, apart, reverse in itertools.product(
            [False, True], repeat=7
        ):
            p = proposal(right={"happened": happened}, apart=apart)
            rows.append(
                {
                    "pair": p,
                    "thenCue": sequence,
                    "directCause": cause,
                    "results": ["F"] if fail else [],
                    "uncertain": not claim,
                    "reverseCue": reverse,
                }
            )
            kinds = [CO]
            if claim:
                if sequence and happened and not reverse:
                    kinds.append(BEFORE)
                if fail:
                    kinds.append(RESULT)
                if cause and not reverse:
                    kinds.append(CAUSE)
            expected.append([] if apart else sorted(kinds))
        with gate("relations") as apply:
            self.assertEqual(apply(rows), expected)

    def test_scope_and_authority(self):
        rows = [
            candidate(proposal(right=r))
            for r in [
                {"scope": "wrong"},
                {"turn": 8},
                {"seq": 5},
                {"start": 3},
                {"id": "x"},
            ]
        ]
        with gate("relations") as apply:
            self.assertEqual(apply(rows), [[]] * len(rows))
            for values in (["G"], ["S", "F"], ["S", "S"], ["C"], ["unknown"]):
                self.assertEqual(
                    apply([{**candidate(proposal()), "results": values}]), [[CO]]
                )
            # A Qwen vote for a causal explanation cannot promote a neutral observation.
            item = example("I got up.", "The machine started.")
            (row,) = project([item], apply)
            self.assertEqual(row["types"], CO)
            self.assertNotIn("confirmed", variants(row, {CO}))
            self.assertIn("confirmed", variants(row, {CO, CAUSE}))
            self.assertNotIn(
                "confirmed", variants({**row, "matched": False}, {CO, CAUSE})
            )
