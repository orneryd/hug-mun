import unittest

from contribution import request
from cover import project, refunds, select, signals


class Cover(unittest.TestCase):
    def test_typed(self):
        q = request("When did the bike arrive?")

        def marked(text):
            return signals(q, project(text, q[0]))

        first, one = marked("Bike arrived Monday.")
        second, two = marked("Bike arrived Tuesday.")
        self.assertEqual(first, second)
        self.assertTrue(one and two and one.isdisjoint(two))
        self.assertTrue(one.isdisjoint(marked("Bike possibly arrived Monday.")[1]))
        self.assertTrue(one.isdisjoint(marked("Bike did not arrive Monday.")[1]))
        self.assertFalse(marked("The bike arrived. The concert was Monday.")[1])
        self.assertFalse(marked("Bike arrived Monday?")[1])

    def test_last_support(self):
        m = {"a": 1, "b": 1, "c": 2}
        self.assertEqual(refunds([("a", 2), ("b", 2)], m, 2, 2, True), ["a"])
        self.assertIsNone(refunds([("a", 2), ("b", 2)], m, 2, 3, True))
        self.assertEqual(refunds([("a", 2), ("b", 2)], m, 3, 3, True), ["a", "b"])

    def test_protect_alternative(self):
        m = {"a": 5, "b": 11}
        args = ([], ["a"], ["b"], m, 3, {"a": 2, "b": 1}, {"a": 5, "b": 5}, 0, 5)
        self.assertEqual(select(*args)[0], [])
        take, drop, c = select(*args, guard=False)
        self.assertEqual((take, drop, c["lost_values"]), (["b"], ["a"], 1))

    def test_rescore(self):
        m = {"a": 1, "b": 2, "c": 2, "d": 4}
        args = (
            ["a"],
            [],
            ["b", "c", "d"],
            m,
            7,
            {"b": 1, "c": 2, "d": 0},
            dict.fromkeys(m, 3),
            9,
            9,
        )
        self.assertEqual(select(*args)[0], ["c", "d"])

    def test_whole_fee_and_displaced_total(self):
        m = {"a": 1, "b": 1, "c": 3}
        args = (
            [],
            ["a", "b"],
            ["c"],
            m,
            3,
            {"a": 3, "b": 2, "c": 4},
            {"a": 3, "b": 3, "c": 6},
            0,
        )
        self.assertEqual(select(*args, 5)[0], [])
        self.assertEqual(select(*args, 6, rank_only=True)[0], [])
        self.assertEqual(select(*args, 6)[0], ["c"])

    def test_price(self):
        m = {"a": 1, "b": 6}
        args = ([], [], list(m), m, 7, {"a": 1, "b": 8}, {"a": 1, "b": 3}, 3, 3)
        self.assertEqual(select(*args)[0], ["a"])
