import unittest
from itertools import product

from identity_slots import Frame, choose, compare, support, weights
from identity_slots_inputs import mask
from identity_slots_vote import quorum


class TestIdentity(unittest.TestCase):
    event = Frame("mara", "repair", ("bike",), False, "mara")

    def link(self, *sources):
        return compare([self.event], sources, weights([sources]))

    def test_conflicting_actor_or_negation(self):
        for other in (
            self.event._replace(actor="tara"),
            self.event._replace(negative=True),
        ):
            link = self.link(other)
            self.assertEqual(link.score, 0)
            self.assertFalse(support(link))
            self.assertIsNone(choose([link]))

    def test_pronoun(self):
        link = self.link(self.event._replace(actor="", subject="she"))
        self.assertTrue(support(link))
        self.assertFalse(support(link, True))
        self.assertIsNone(choose([link], True))

    def test_no_splicing(self):
        link = self.link(
            self.event._replace(action="buy"), self.event._replace(objects=("kettle",))
        )
        self.assertFalse(support(link))
        self.assertLess(link.score, self.link(self.event).score)

    def test_ties(self):
        x = self.link(self.event)
        self.assertEqual(choose([x, x], True), 0)
        self.assertIsNone(choose([]))

    def test_time_mask(self):
        self.assertEqual(
            mask("On May 4, 2025 at 9:15 am"), mask("On July 2 at 10:20 pm")
        )
        self.assertEqual(mask("two minutes ago"), "TIME")

    def test_quorum(self):
        for group in product(range(4), repeat=3):
            expected = next((x for x in group if x and group.count(x) >= 2), 0)
            self.assertEqual(quorum(*group), expected, group)
