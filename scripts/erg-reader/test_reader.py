import unittest

from grammar_vote import Event, agreed, events, score, vote
from owner_rank import question
from units import best


class ReaderTests(unittest.TestCase):
    def setUp(self):
        self.q = Event(0, "help", "mara", "jo")

    def test_direction(self):
        self.assertEqual(score(self.q, self.q), 8)
        self.assertEqual(score(self.q, Event(2, "help", "jo", "mara")), 2)
        self.assertEqual(score(self.q, Event(2, "call", "mara", "jo")), 0)

    def test_no_splicing(self):
        l = Event(2, "help", "mara", "")
        r = Event(2, "help", "", "jo")
        self.assertEqual(vote([self.q], [l, r]), 5)
        self.assertEqual(agreed([{l}, {r}]), {Event(2, "help", "", "")})

    def test_no_substitution(self):
        self.assertEqual(vote([], []), 0)
        self.assertEqual(vote([self.q], []), 0)
        self.assertEqual(agreed([]), set())
        self.assertEqual(agreed([{self.q}, set()]), set())
        self.assertEqual(agreed([{self.q}, {self.q._replace(start=1)}]), set())

    def test_agreement(self):
        other = self.q._replace(actor="ian")
        wanted = {self.q._replace(actor="")}
        for readings in [[{self.q}, {other}], [{other}, {self.q}]]:
            self.assertEqual(agreed(readings), wanted)
        self.assertEqual(agreed([{self.q, other}]), set())

    def test_unbound(self):
        doc = "She helped it."
        row = [0, 14, 4, 10, "help", [0, 3], [11, 14], []]
        result = list(events(doc, 0, [row]))
        self.assertEqual(result, [Event(4, "help", "", "")])
        self.assertEqual(vote(result, result), 2)

    def test_long_passage(self):
        doc = " " * 300 + "Mara helped Jo."
        f = [300, len(doc), 305, 311, "help", [300, 304], [312, 315], []]
        self.assertEqual(list(events(doc, 3, [f])), [self.q._replace(start=305)])
        f[5] = [0, 9999]
        with self.assertRaises(ValueError):
            list(events(doc, 3, [f]))

    def test_passage(self):
        q = question("When did Mara visit London?")
        self.assertEqual(
            best(q, "Mara visited London? Mara visited London in 2023. Mara in 2021."),
            "Mara visited London in 2023.",
        )

    def test_missing_or_extra_reading(self):
        e = self.q._replace(actor="")
        self.assertEqual(agreed([{self.q}, {e}]), {e})
        self.assertEqual(agreed([{self.q}]), {self.q})
