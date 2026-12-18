import unittest

from quantity_ingest import mentions
from quantity_rules import ask, classify_source, decide
from quantity_trial import probes, request


def source(text):
    for row, _ in mentions("s", 1, text):
        code, u, v, _ = classify_source(text, row)
        yield row | {"sourceRole": code, "origin": u, "target": v, "role": code}


def answers(text, question):
    return [
        n
        for r in source(text)
        if (n := decide(request(r, "source", ask(question), 1))[1]) is not None
    ]


class TestQuantity(unittest.TestCase):
    def test_same_delay_different_gap(self):
        delay = "Launch was delayed by four days."
        for sentence, gap in [
            (" Approval was recorded.", []),
            (" Launch happened two days after approval.", [2]),
            (" Approval happened six days before launch.", [6]),
        ]:
            text = delay + sentence
            self.assertEqual(answers(text, "How late was launch?"), [4])
            self.assertEqual(
                answers(text, "How many days passed between approval and launch?"), gap
            )
            self.assertEqual(
                answers(text, "How many days passed between launch and approval?"), []
            )
            self.assertEqual(answers(text, "How long did launch last?"), [])

    def test_mixed(self):
        text = "Testing lasted one week. Release finished two days ahead of schedule. Release happened three days after approval."
        self.assertEqual(answers(text, "How long did testing last?"), [7])
        self.assertEqual(answers(text, "How late was the release?"), [-2])
        self.assertEqual(
            answers(text, "How many days after approval did release happen?"), [3]
        )
        self.assertEqual(answers(text, "How long did approval last?"), [])

    def test_reject(self):
        for text in (
            "Approval took about two days.",
            "Testing lasted four days. Correction, it lasted five days.",
            "Launch was not delayed by 4 days.",
            "If approval took one week, would it matter?",
            "They meet every 2 weeks.",
        ):
            self.assertTrue(all(x["sourceRole"] == "U" for x in source(text)))
        for text in ("2.5 days", "9999 days", "-5 days"):
            self.assertEqual(list(source(text)), [])
        r = next(source("It caused a 4-day delay."))
        self.assertEqual(
            decide(request(r, "source", ("delay", "a", "b"), 1)), [4, None]
        )

    def test_scope_cutoff_direction(self):
        cases = list(probes())
        self.assertEqual(len(cases), 80)
        for i, x in enumerate(cases):
            self.assertEqual(decide(x)[1] is not None, i % 16 == 0, i)
        r = next(source("Approval happened two days before launch."))
        self.assertEqual(
            decide(
                request(r | {"role": "G"}, "guarded", ("gap", "approval", "launch"), 1)
            ),
            [None, None],
        )

    def test_explicit_task_binding(self):
        from quantity_delays import bind

        for text in [
            "We delayed the inspection by four days.",
            "A 4-day delay of the inspection.",
        ]:
            row, _ = next(mentions("s", 1, text))
            x = bind(text, row)
            self.assertEqual(x["origin"], "inspection/planned")
            q = ask("How late was the inspection?")
            self.assertEqual(decide(request(x, "source", q, 1)), [4, 4])
            self.assertEqual(
                decide(request(x, "source", ("gap", *q[1:]), 1)), [4, None]
            )
        for text in [
            "We delayed it by four days.",
            "We never delayed the inspection by four days.",
            "A 4-day delay.",
            "We delayed a review by four days or more.",
        ]:
            row, _ = next(mentions("s", 1, text))
            self.assertIsNone(bind(text, row))
