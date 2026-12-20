import unittest

from operation_router import (
    accept,
    choose,
    difference,
    fragment,
    measure,
    route,
    spread,
)


class RouterTests(unittest.TestCase):
    def test_route(self):
        for text, op in [
            ("Which sighting first came to mind?", "observed"),
            ("Which was reported first?", "receipt"),
            ("How many days between finishing the work and the test?", "gap"),
            ("How long did the test last?", "duration"),
            ("How many days late was the repair?", "deviation"),
            ("How much longer did we study?", "difference"),
            ("List my updates in chronological order.", "sequence"),
            ("Which training happened first?", "sequence"),
            ("Can you explain this?", "other"),
        ]:
            self.assertEqual(route(text), op, text)

    def test_units(self):
        self.assertEqual(difference("I studied 4 hours then 5 hours."), (4, 5, "hour"))
        self.assertEqual(difference("From 60% to 85%"), (60, 85, "%"))
        self.assertIsNone(difference("4 days then 5 hours"))
        self.assertIsNone(difference("1.5 hours then 2 hours"))
        self.assertIsNone(difference("2 days, 3 days and 4 days"))

    def test_quantities(self):
        self.assertEqual(measure("Testing lasted two weeks.")[0:2], ("D", 14))
        self.assertEqual(measure("Launch was delayed by 2 days.")[0:2], ("L", 2))
        self.assertIsNone(measure("Would it take 2 days?"))
        self.assertIsNone(measure("Testing took 3 days or 4 days."))
        self.assertIsNone(measure("Testing might have lasted 3 days."))

    def test_gate(self):
        q = "How long did rocket testing last?"
        r = {
            "text": "Rocket testing lasted 5 days.",
            "value": 5,
            "kind": "D",
            "risk": False,
        }
        self.assertEqual(choose("duration", q, [r])[0], r)
        self.assertIsNone(choose("deviation", q, [r])[0])
        self.assertIsNone(choose("duration", q, [r, {**r, "value": 9}])[0])
        self.assertIsNone(choose("duration", q, [{**r, "risk": True}])[0])
        self.assertFalse(accept(True, True, False, False))

    def test_breadth(self):
        text = "elsewhere " * 50 + "rocket launch"
        a, b = fragment(text, 24, {"rocket"})
        self.assertIn("rocket", text[a:b])
        self.assertLessEqual(b - a, 24)
        bank = {f"u{i}": [(0, len(text), text)] for i in range(192)}
        size, selected = spread(bank, list(bank), "rocket launch")
        self.assertEqual(len(selected), 192)
        self.assertLessEqual(size, 16000)
        self.assertEqual(fragment("abc", 2, set()), (0, 0))

    def test_requested_units(self):
        from operation_router_more import typed

        self.assertEqual(
            typed("How many more bikes? 3 bikes versus 6 bikes."), (3, "bike")
        )
        self.assertEqual(
            typed("I worked 3 hours and then 7 hours. How much longer?"), (4, "hour")
        )
        self.assertIsNone(typed("How many more bikes? 30% to 50%"))
        self.assertIsNone(typed("How many more bikes? 3 cars and 6 cars"))
        self.assertIsNone(
            typed("How many more bikes? 3 bikes per day versus 4 bikes per day")
        )
        self.assertIsNone(typed("How many more bikes? 3 bikes and 6 cars"))
        self.assertIsNone(typed("How many more bikes? 3 bikes or 6 bikes?"))

    def test_intervals(self):
        from operation_router_more import order

        self.assertEqual(order((1, 3), (4, 6)), -1)
        self.assertEqual(order((1, 3), (3, 6)), "U")
        self.assertEqual(order((4, 4), (4, 4)), 0)
        self.assertEqual(order(None, (4, 4)), "U")
        self.assertEqual(order((8, 9), (4, 6)), 1)

    def test_source_address(self):
        from operation_router_dense import restore_compact

        text = "One line.\nA second line."
        bank = {"u12345": [(40, 40 + len(text), text)]}
        cost, x = restore_compact(bank, {"u12345": [(0, 3, 12)]})
        self.assertEqual(x["u12345"], [(43, 52, text[3:12])])
        self.assertEqual(cost, len("9ix.17 ") + 10)
