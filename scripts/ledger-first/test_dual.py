"""Check both the compiled admission interface and causal replay."""

import unittest

from dual_graph import deterministic, gate
from dual_history import replay
from dual_infer import evidence


def proposal(vote="C", left=None, right=None, **overrides):
    a = {
        "scope": "s",
        "id": "x",
        "turn": 3,
        "seq": 1,
        "text": "tried",
        "start": 0,
        "stop": 5,
        "intent": "report",
        "tried": True,
        "happened": True,
    }
    b = {
        **a,
        "id": "y",
        "seq": 2,
        "start": 6,
        "stop": 11,
        "text": "broke",
        "tried": False,
    }
    return {
        "a": a | (left or {}),
        "b": b | (right or {}),
        "vote": vote,
        "apart": False,
        "support": [vote],
    } | overrides


class DualTest(unittest.TestCase):
    def test_admission(self):
        valid = [proposal(x) for x in "GSFPZC"] + [
            proposal("G", right={"intent": "plan", "happened": False}),
            proposal(support=["F", "C"]),
        ]
        bad = [
            proposal("N"),
            proposal(""),
            proposal("X"),
            proposal(apart=True),
            proposal(support=[]),
            proposal(support=["C", "C"]),
            proposal(support=["C", "Z"]),
            proposal("S", support=["F", "S"]),
        ]
        bad.extend(
            proposal(left=o)
            for o in [
                {"happened": False},
                {"intent": "request"},
                {"text": "     "},
                {"id": ""},
            ]
        )
        bad.extend(
            proposal(right=o)
            for o in [
                {"intent": "plan"},
                {"turn": 4},
                {"id": "x"},
                {"scope": "t"},
                {"seq": 3},
                {"start": 4, "stop": 9},
                {"stop": 10},
            ]
        )
        with gate() as apply:
            self.assertEqual(
                apply(valid),
                [
                    {
                        "scope": "s",
                        "src": "x",
                        "dst": "y",
                        "recorded": 2,
                        "code": x["vote"],
                    }
                    for x in valid
                ],
            )
            self.assertEqual(apply(bad), [None] * len(bad))

    def test_cues(self):
        self.assertEqual(evidence("it didn’t work."), ["F"])
        self.assertEqual(
            deterministic(proposal(support=evidence("it partly worked"))), "N"
        )
        self.assertEqual(
            deterministic(proposal(support=evidence("it stayed the same"))), "Z"
        )

    def test_history(self):
        # An intervening plan cannot displace the last action. All clauses in
        # the current report see the same prior turn.
        events = [
            (1, "a", "bike", True, False),
            (1, "b", "bike", True, False),
            (2, "c", "bike", False, True),
            (3, "d", "bike", True, True),
            (3, "e", "bike", False, False),
            (4, "f", "other", True, False),
            (5, "g", "bike", True, False),
            (6, "h", "", True, False),
        ]
        expected = [
            ("c", "b", True),
            ("d", "b", True),
            ("e", "b", False),
            ("g", "d", False),
        ]
        self.assertEqual(list(replay(events)), expected)
        for length in range(len(events) + 1):
            prefix = list(replay(events[:length]))
            self.assertEqual(prefix, expected[: len(prefix)])
        with self.assertRaises(ValueError):
            list(replay(events[::-1]))

    def test_support(self):
        from dual_support import bind, sensitivity

        spans = {
            "a": {"Turn": 1, "Previous": "", "Next": "b"},
            "b": {"Turn": 1, "Previous": "a", "Next": "c"},
            "c": {"Turn": 1, "Previous": "b", "Next": ""},
            "d": {"Turn": 2, "Previous": "", "Next": ""},
        }
        arms = {"dual": (["a"], ["d"]), "history": (["a"], ["b", "c", "d"])}
        paths = {"a": spans["a"]}
        bind(arms, paths, spans)
        self.assertEqual(arms["support"], (["a"], ["b", "c", "d"]))
        turns = [{"role": "user", "id": i} for i in [10, 20]]
        q = {"source_chat_ids": [10, [10], [20], [20, 10], [10, 20]]}
        self.assertEqual(sensitivity(q, turns, paths, ["a", "b"]), (3, 2))
        self.assertEqual(sensitivity(q, turns, paths, ["a", "d"]), (3, 3))
