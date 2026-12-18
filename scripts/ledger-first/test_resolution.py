import unittest
from unittest.mock import Mock

from endpoint_refs import fragments, mask, reports, resolve, shortlist
from resolve_suffix import assertion
from resolve_trial import bind, controls, infer, stated


class ResolutionTest(unittest.TestCase):
    def test_after(self):
        self.assertEqual(
            fragments("How many days after approval did launch happen?"),
            ("approval ", "launch happen"),
        )
        self.assertEqual(
            fragments("How long did it take to launch after approval?")[0], "approval"
        )
        self.assertIsNone(fragments("What is the duration?"))

    def test_no_generated_hints(self):
        p = {
            "ids": [7],
            "evidence": "[Turn 7] invented 8 weeks. A short sentence. Other",
        }
        self.assertEqual(
            list(reports(p, {7: "A short sentence. Other event."})),
            [(7, 0, "A short sentence.")],
        )

    def test_no_numbers(self):
        self.assertEqual(
            mask("On June 4, 2024, it took four weeks and 28 days."),
            "On _, it took _ weeks and _ days.",
        )
        self.assertEqual(mask("2024-03-04 91%"), "_ _")

    def test_no_requests(self):
        ask = Mock()
        for ref in ["missing", "rental agreement"]:
            s = shortlist(ref, [(2, 0, "signed the rental agreement")])
            self.assertEqual(resolve(s, ask), {"vote": 0, "key": ""})
        ask.assert_not_called()

    def test_ambiguous(self):
        s = shortlist(
            "rental agreement", [(2, 0, "rental agreement"), (3, 1, "rental agreement")]
        )
        ask = Mock(return_value={"role": "U", "key": "k"})
        self.assertEqual(resolve(s, ask), {"vote": 0, "key": "k"})
        ask.assert_called_once()
        self.assertEqual(ask.call_args.args[1], "ABU")

    def test_skip_join(self):
        s = shortlist("rental agreement", [(2, 0, "rental agreement")]) | {"vote": 1}
        fetch = Mock()
        for side in [s, s | {"locked": 0, "vote": 0}, s | {"locked": 0, "vote": 2}]:
            self.assertEqual(infer(bind("x", [s, side], True, fetch)), [False, None])
        fetch.assert_not_called()

    def test_date_semantics(self):
        for s in [
            "I collected the garage keys four days late.",
            "I plan to collect the garage keys on 2024-03-02.",
            "I collected the garage keys on 2024-03-02 or 2024-03-04.",
            "I never collected the garage keys on 2024-03-02.",
            "I collected the truck on 2024-03-02.",
            "I collected the garage keys by 2024-03-02.",
        ]:
            self.assertEqual(stated("x", 1, "collected garage keys", s), 0, s)
        self.assertGreater(
            stated("x", 1, "garage deadline", "The garage deadline is on 2024-03-02."),
            0,
        )

    def test_gaps(self):
        self.assertEqual(
            list(map(infer, controls())), [[True, x] for x in (5, 1, None, None, 0)]
        )

    def test_trailing_advice(self):
        fact = "I signed the rental agreement on 2024-03-02"
        mixed = fact + ", what do I do next?"
        self.assertEqual(assertion(mixed), fact)
        self.assertEqual(stated("x", 1, "signed rental agreement", mixed), 0)
        self.assertGreater(
            stated("x", 1, "signed rental agreement", assertion(mixed)), 0
        )
        for text in [
            "If " + mixed,
            fact + ", what if that date is incorrect?",
            fact + ", or was it yesterday?",
            fact + ", how about 2024-03-03?",
            "Did I sign on 2024-03-02?",
        ]:
            self.assertEqual(assertion(text), text)
