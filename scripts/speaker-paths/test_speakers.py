import unittest

from preference import preference, stream


class PreferenceTests(unittest.TestCase):
    def test_roles(self):
        self.assertEqual(preference("What did you recommend for my bike?"), "assistant")
        self.assertEqual(preference("When did I leave?"), "user")
        self.assertEqual(preference("What was your previous response?"), None)
        self.assertEqual(preference("Which of your suggestions did I try?"), None)
        self.assertIsNone(preference("When did our team leave?"))
        self.assertIsNone(preference("What about “when did I leave?”"))
        self.assertIsNone(preference("Did Ingrid receive the package?"))
        self.assertIsNone(preference("What happened to my bike?"))

    def test_too_long(self):
        costs = {"a": 180, "b": 18}
        pages, spent = stream(["a", "b"], costs, {}, {}, set(), 6, 100)
        self.assertEqual(pages, [["b"], [], [], ["a"]])
        self.assertLessEqual(max(spent), 100)
        self.assertEqual(
            stream(["a", "b"], costs, {}, {}, set(), 2, 100)[0], [["b"], []]
        )

    def test_atomic(self):
        group = {"x": ("x", "y"), "y": ("x", "y")}
        pages, spent = stream(
            ["r", "x", "y", "z"],
            {"x": 44, "y": 45, "r": 50, "z": 15},
            group,
            {"r": "x"},
            set(),
            6,
            100,
        )
        self.assertEqual(pages, [["z"], [], ["r", "x", "y"]])
        self.assertLessEqual(max(spent), 100)

    def test_broad(self):
        from compare import BROAD

        from reports_read import route

        self.assertIsNone(route("Which reports may be earlier or later?"))
        for text, want in [
            ("Which reports may be earlier or later?", None),
            ("Which original report is being repeated?", "original"),
            ("Where is the quoted account?", "relay"),
        ]:
            self.assertEqual(route(text), want)
            self.assertIsNone(BROAD.search(text))

    def test_reorder_keeps_alternatives(self):
        from preference import orders

        rows = {"a": ["a", "r"], "b": ["b", "s"]}
        costs = dict.fromkeys("arbs", 50)
        for role, first in [("user", "a"), ("assistant", "r")]:
            results = dict(orders(["a", "b"], rows, costs, {"a": 0, "b": 1}, role))
            for order in results.values():
                self.assertCountEqual(order, costs)
            self.assertEqual(results["speaker"][0], first)
