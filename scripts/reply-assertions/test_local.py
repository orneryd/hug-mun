import unittest

from contribution import contribution, features, request
from local_score import parts, prepare, score
from protect import trade


class Local(unittest.TestCase):
    def test_no_pooling(self):
        q = request("When did the bike arrive?")
        p = features("Shipment update")
        text = "The bike arrived. The concert was Monday."
        self.assertEqual(contribution(q, p, features(text)).total(), 3)
        self.assertEqual(score(q, p, prepare(text)), (1, 1, 1, 0))

    def test_same_span(self):
        q = request("When did the bike arrive?")
        self.assertEqual(
            score(q, features("Update"), prepare("Hi. The bike arrived Monday.")),
            (3, 0, 3, 1),
        )

    def test_address_and_tie(self):
        q = request("When was the bike fixed?")
        p = features("Equipment")
        text = "Bike fixed Monday. Bike fixed Tuesday."
        units = prepare(text)
        self.assertEqual(score(q, p, units), score(q, p, units + units))
        self.assertEqual(score(q, p, units).index, 0)
        self.assertEqual(len(units), 2)

    def test_context(self):
        q = request("When was the bike fixed?")
        p = features("Bike fixed?")
        self.assertEqual(score(q, p, prepare("Yes, yesterday.")), (4, 4, 0, 0))
        self.assertEqual(score(q, p, prepare("No idea.")).best, 0)

    def test_limits(self):
        q = request("When was the bike fixed?")
        self.assertEqual(
            score(q, features("Bike fixed?"), prepare("Yes. Maybe not.")).best, 2
        )

    def test_split(self):
        self.assertEqual(
            parts("£3.25; paid.\n\nAny news? OK!"),
            ["£3.25;", "paid.", "Any news?", "OK!"],
        )
        self.assertEqual(
            score(request("When?"), features(""), prepare(" ")), (0, 0, 0, -1)
        )

    def test_whole_fee(self):
        for total in (127, 128, 129):
            take, _, _ = trade(["body"], [], {"body": 7}, {"body": 128}, total, 2000)
            self.assertEqual(take, [] if total < 128 else ["body"])
