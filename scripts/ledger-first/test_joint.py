import unittest
from unittest.mock import Mock

from joint_refs import assertions, cut, hide, pairs, rank, request, strong
from joint_trial import bind, infer, probes


def story(text):
    index = list(assertions("s", [(1, text)]))
    refs = ["signed rental agreement", "collected garage keys"]
    l, r = [rank(x, index) for x in refs]
    return {"refs": refs, "left": l, "right": r, "options": pairs(l, r), "vote": 0}


class JointTest(unittest.TestCase):
    def test_same_turn(self):
        first = "I signed the rental agreement on 2024-03-01"
        last = "I collected the garage keys on 2024-03-06"
        for x, y in [(first, last), (last, first)]:
            text = f"{x} and {y}, what should I do next?"
            row = story(text)
            for arm in ("independent", "joint", "assisted"):
                r = bind("s", row, arm, {1: text})
                self.assertEqual(infer(r), [True, 5])
                self.assertEqual(text[r["loA"] : r["hiA"]], first)
                self.assertEqual(text[r["loB"] : r["hiB"]], last)
            self.assertEqual(infer(bind("s", row, "apart", {1: text})), [False, None])

    def test_distinct(self):
        text = "I received the garage keys with the rental agreement."
        self.assertFalse(story(text)["options"])
        self.assertFalse(story(text + " " + text)["options"])

    def test_uncertainty(self):
        for text in [
            "If I signed the rental agreement and I collected keys.",
            "I never signed it.",
            "Could I have collected keys?",
            "I signed it or maybe I didn't.",
        ]:
            self.assertFalse(list(cut(text)))

    def test_identifiers(self):
        self.assertNotEqual(hide("sprint 7"), hide("sprint 8"))
        self.assertEqual(
            hide("four days later on April 1, 2024"),
            hide("two days later on March 4, 2023"),
        )

    def test_missing_and_locked(self):
        ask = Mock()
        opts = story("I signed the rental agreement. I collected the garage keys.")[
            "options"
        ]
        self.assertTrue(strong(opts))
        for choices in (opts, []):
            self.assertEqual(request([], choices, ask)["key"], "")
        ask.assert_not_called()

    def test_tie(self):
        text = "I signed the rental agreement. I collected garage keys. I collected garage keys!"
        row = story(text)
        ask = Mock(return_value={"role": "U", "key": "test"})
        row.update(request(row["refs"], row["options"], ask))
        ask.assert_called_once()
        self.assertFalse(infer(bind("s", row, "assisted", {}))[0])

    def test_boundaries(self):
        valid = next(probes())
        for changed in (
            {"hiA": 5},
            {"slotA": 1},
            {"scopeA": "x"},
            {"turnB": 0},
            {"loB": 8},
            {"lenB": 9},
        ):
            self.assertEqual(infer(valid | changed), [False, None])
        for changed in ({"dayA": 0}, {"dayB": 4}, {"dayB": 3652060}):
            self.assertEqual(infer(valid | changed), [True, None])
        self.assertEqual(infer(valid | {"dayB": 5}), [True, 0])
