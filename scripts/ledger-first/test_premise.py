import unittest

from premise_ingest import decide, evidence, mentions


def make(t, s, scope="a"):
    return next(x | {"id": t} for x in mentions(scope, t, s) if x["kind"] != "request")


class Promotion(unittest.TestCase):
    def setUp(self):
        self.p = make(
            3,
            "Now that I mailed three blue parcels on April 1, how should I track them?",
        )
        self.a = make(1, "I mailed three blue parcels on April 1.")
        self.b = make(5, "I mailed 3 blue parcels on April 1, 2024.")

    def test_positive(self):
        self.assertTrue(evidence(self.p, self.a))
        self.assertEqual(decide(self.p, [self.a, self.b])["level"], 2)
        self.assertEqual(decide(self.p, [self.b, self.a])["level"], 2)
        self.assertEqual(decide(self.p, [self.b])["level"], 1)

    def test_spurious(self):
        for s in [
            "I plan to mail three blue parcels on April 1.",
            "I mailed three blue parcels, can you check?",
            "After I mailed three blue parcels, what next?",
            "Alex mailed three blue parcels.",
            "I mailed four blue parcels.",
            "I mailed three green parcels.",
            "I mailed three blue parcels on May 1.",
            "I almost mailed three blue parcels.",
            "I mailed three blue parcels again.",
        ]:
            rows = [
                x | {"id": 7} for x in mentions("a", 7, s) if x["kind"] != "request"
            ]
            self.assertEqual(decide(self.p, rows)["level"], 0, s)
        for x in [
            self.a | {"scope": "b"},
            self.a | {"turn": 3},
            self.a | {"wording": self.p["wording"]},
        ]:
            self.assertFalse(evidence(self.p, x))

    def test_ambiguity(self):
        for x in [
            make(8, "I never mailed three blue parcels."),
            make(8, "I mailed three blue parcels on April 2."),
            make(8, "I mailed two blue parcels."),
            make(8, "I mailed three blue parcels on April 1, 2023."),
        ]:
            self.assertTrue(decide(self.p, [self.a, self.b, x])["conflict"])
            self.assertEqual(decide(self.p, [self.a, self.b, x])["level"], 0)
        self.assertEqual(decide(self.p, [self.a, self.a | {"turn": 9}])["level"], 1)

    def test_no_self(self):
        for s in [
            "If I mailed three blue parcels, is it too late?",
            "Did I mail three blue parcels?",
            "I mailed three blue parcels, did I?",
            "What if I mailed three blue parcels?",
        ]:
            self.assertFalse(
                [x for x in mentions("a", 1, s) if x["kind"] == "premise"], s
            )


class Specificity(unittest.TestCase):
    def claim(self, t, text):
        return [
            x | {"id": t}
            for x in mentions("a", t, text, True)
            if x["kind"] in ("premise", "report")
        ]

    def test_present(self):
        for s in [
            "I need advice, what should I do?",
            "I feed the cat.",
            "I speed through town.",
        ]:
            self.assertFalse(self.claim(4, s))

    def test_topic(self):
        p = self.claim(1, "I dedicated 2 hours to maps, what next?")[0]
        a = self.claim(2, "I dedicated 2 hours to astronomy.")[0]
        b = self.claim(3, "I dedicated 2 hours to maps.")[0]
        self.assertFalse(evidence(p, a))
        self.assertTrue(evidence(p, b))
        self.assertEqual(decide(p, [a, b])["level"], 0)

    def test_typed_replay(self):
        from premise_verify import verify

        p = self.claim(5, "After I mailed three blue parcels, what next?")[0]
        a = self.claim(8, "I mailed three blue parcels on March 1.")[0]
        b = self.claim(2, "I just mailed three blue parcels on March 1, 2024.")[0]
        self.assertEqual(decide(p, [a, b])["level"], 2)
        self.assertFalse(evidence(p, b | {"tail": "different"}))
        verify(
            [
                (p, xs)
                for xs in [
                    [],
                    [p],
                    [a],
                    [a, b],
                    [a, a],
                    [a, b | {"tail": "different"}],
                    [a, b | {"kind": "denial"}],
                    [a, b | {"day": 2}],
                    [p | {"kind": "report"}],
                ]
            ]
        )


class Boundary(unittest.TestCase):
    def claim(self, t, text):
        return next(
            x | {"id": t}
            for x in mentions("a", t, text, "guarded")
            if x["kind"] in ("premise", "report")
        )

    def test_numbers(self):
        a = self.claim(5, "I increased the subscribers to 1,100, what next?")
        b = self.claim(2, "I increased the subscribers to 1,900.")
        self.assertNotEqual(a["tail"], b["tail"])

    def test_echo(self):
        a = self.claim(5, "I met Sam, what next?")
        b = self.claim(2, "I've met Sam.")
        self.assertFalse(evidence(a, b))

    def test_non_echo_with_date(self):
        from premise_verify import verify

        p = self.claim(5, "After I mailed three blue parcels, what next?")
        a = self.claim(1, "I mailed three blue parcels on April 1.")
        b = self.claim(2, "I mailed three blue parcels.")
        self.assertTrue(evidence(p, a))
        self.assertFalse(evidence(p, b))
        self.assertEqual(decide(p, [a, b])["level"], 1)
        verify([(p, [a]), (p, [b]), (p, [a, b])])
