import unittest

from preference import LIMIT, stream
from reserve_roles import buy, protect


class TestEarly(unittest.TestCase):
    def setUp(self):
        self.fees = {
            "lock": 29000,
            "end": 2900,
            "small": 1100,
            "other": 901,
            "fill": 1200,
            "big": 2001,
        }
        self.tail = list(self.fees)
        self.plan = {"lock", "end"}
        self.price = stream(["lock", "end"], self.fees, {}, {}, set(), 1)[1][0]

    def reserve(self, queue, late=False, pins=None, groups=None, visible=None):
        return buy(
            queue,
            visible or set(),
            self.plan,
            {"lock"} if pins is None else pins,
            self.tail,
            self.fees,
            groups or {},
            {},
            self.price,
            late,
        )

    def test_refill(self):
        k, page, cost = self.reserve(["big", "small"])
        self.assertEqual((k, page), ("small", {"lock", "small", "other"}))
        self.assertEqual(cost, self.price - 2900 + 1100 + 901)
        self.assertLessEqual(cost, LIMIT)

    def test_too_late(self):
        self.assertEqual(self.reserve(["small"], True), (None, self.plan, self.price))

    def test_pinned(self):
        self.assertEqual(
            self.reserve(["small"], pins=self.plan), (None, self.plan, self.price)
        )

    def test_whole_group(self):
        group = ("small", "other")
        groups = {k: group for k in group}
        self.assertIsNone(self.reserve(["small"], groups=groups)[0])
        self.fees["other"] = 900
        k, page, _ = self.reserve(["small"], groups=groups)
        self.assertEqual(k, "small")
        self.assertTrue(set(group) <= page)

    def test_repeat(self):
        group = ("small", "other")
        k, page, _ = self.reserve(
            ["small"], groups={k: group for k in group}, visible={"other"}
        )
        self.assertEqual(k, "small")
        self.assertNotIn("other", page)

    def test_no_match(self):
        self.assertEqual(self.reserve([]), (None, self.plan, self.price))

    def test_protections(self):
        keys = set("abcdef")
        self.assertEqual(
            protect(
                keys, {"a": "b", "c": "g"}, {"b": "a"}, {"g": ("g", "h")}, {"d"}, {"e"}
            ),
            set("abcde"),
        )

    def test_late_when_room(self):
        self.fees["other"] = 10
        self.assertEqual(
            self.reserve(["other"], True),
            ("other", self.plan | {"other"}, self.price + 10),
        )
