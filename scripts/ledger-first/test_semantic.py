import unittest

from semantic_ingest import mentions, prepare, shortlist, verify, vote
from semantic_panel import links_for_scope


def claims(*texts):
    raw = dict(enumerate(texts, 1))
    rows = [
        r
        for turn, s in raw.items()
        for r in mentions("x", turn, s, "guarded")
        if r["kind"] != "request"
    ]
    return prepare([r | {"id": j} for j, r in enumerate(rows)], raw)


class Semantic(unittest.TestCase):
    premise = "Now that I fixed two brass clocks on July 11, what should I clean?"
    report = "I repaired 2 brass clocks on July 11."

    def test_accepted_paraphrase(self):
        p, r = claims(self.premise, self.report)
        self.assertEqual(shortlist(p, [r]), [r])
        flags, _ = verify(p, r, [r], "S")
        self.assertEqual(
            flags,
            {
                "anchor": True,
                "conflict": False,
                "admissible": True,
                "witnesses": 1,
                "rule": True,
                "joint": True,
            },
        )
        for v in ("U", "D", "S.", "s", "Same", "", "S\nD", "unsampled"):
            d, _ = verify(p, r, [r], vote(v))
            self.assertTrue(d["rule"])
            self.assertFalse(d["joint"])
        self.assertFalse(verify(p, r, [], "S")[0]["joint"])

    def test_denial_outside_shortlist(self):
        p, r, no = claims(
            self.premise, self.report, "I never repaired two brass clocks."
        )
        self.assertEqual(no["kind"], "denial")
        self.assertEqual(shortlist(p, [r, no]), [r])
        for xs in ([r, no], [no, r]):
            result, _ = verify(p, r, xs, "S")
            self.assertTrue(result["conflict"])
            self.assertFalse(result["rule"] or result["joint"])

    def test_no_model_tiebreak(self):
        p, r, b = claims(
            self.premise, self.report, "I repaired two brass clocks on July 11."
        )
        for xs in ([r, b], [b, r]):
            d, _ = verify(p, r, xs, "S")
            self.assertEqual(d["witnesses"], 2)
            self.assertFalse(d["joint"])

    def test_identity_requirements(self):
        p, r = claims(self.premise, self.report)
        for key, value in {
            "actor": "we",
            "action": "broke",
            "object": "clock",
            "kind": "intention",
            "scope": "elsewhere",
            "safe": False,
            "turn": p["turn"],
            "core": p["core"],
            "wording": p["wording"],
            "day": 12,
            "count": 3,
            "anchor": False,
            "tail": "other",
        }.items():
            bad = r | {key: value}
            flags, _ = verify(p, bad, [bad], "S")
            self.assertFalse(flags["rule"] or flags["joint"], key)

    def test_context_qualifiers(self):
        for other in (
            "I mailed 2 books to Troy.",
            "I mailed 2 books from Mesa.",
            "I mailed 2 books to Mesa for Nora.",
        ):
            p, r = claims(
                "Now that I shipped two books to Mesa, what comes next?", other
            )
            self.assertTrue(shortlist(p, [r]))
            self.assertFalse(verify(p, r, [r], "S")[0]["joint"])
        p, r = claims(
            "Now that I repaired my bike, what comes next?", "I fixed my bicycle."
        )
        self.assertFalse(verify(p, r, [r], "S")[0]["anchor"])

    def test_unsupported_and_verified_levels(self):
        rows = claims(self.premise, self.report)
        for expected, rule, joint in (
            (0, False, False),
            (1, True, False),
            (2, True, True),
        ):
            pair = {
                "p": "0",
                "r": "1",
                "vote": "S" if joint or not rule else "U",
                "rule": str(rule),
                "joint": str(joint),
                "conflict": "False",
            }
            result = links_for_scope(rows, [pair])
            self.assertEqual(result[0]["level"], expected)
            self.assertEqual(result[0]["links"], [1])
        self.assertEqual(
            links_for_scope(
                rows, [pair | {"rule": "False", "joint": "False", "vote": "U"}]
            ),
            [],
        )
        with self.assertRaises(AssertionError):
            links_for_scope(rows, [pair | {"rule": "False"}])
