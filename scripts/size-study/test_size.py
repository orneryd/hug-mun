import unittest
from compare import lookup, metrics
from inspect_copy import strip_label


class Study(unittest.TestCase):
    def test_label(self):
        for s in ("**Axle: new [X9]**", "axle: new [X9]", "new [X9]"):
            self.assertEqual(strip_label(s, "axle"), "new [X9]")
        for s in (
            "Truck: new [X9]",
            "Axle: new [X8]",
            "Axle: new [X9]\nother [T8]",
            "not new [X9]",
        ):
            self.assertNotEqual(strip_label(s, "axle"), "new [X9]")

    def test_abstain(self):
        rows = ["axle: new [X9]", "truck: lost [T8]"]
        self.assertEqual(lookup("show AXLE", rows), "new [X9]")
        for q in ["axles", "axle or truck", "car"]:
            self.assertIsNone(lookup(q, rows))
        self.assertIsNone(lookup("axle", rows + ["axle: lost [T8]"]))

    def test_both_orders(self):
        def item(a, b, text):
            return dict(scores=[a, b], copy=dict(tokens=[1, 2], decode=100, text=text))

        keys = [dict(lines=["axle: new [X9]", "truck: lost [T8]"])]
        left = item(2, 1, "new [X9]")
        for right in (item(2, 1, "lost [X9]"), item(1, 1, "new [T8]")):
            out = metrics(keys, [[left, right]])
            self.assertEqual(
                [out[k] for k in ("select", "copy", "mixed", "copy_single")],
                [0, 0, 1, 1],
            )
        out = metrics(keys, [[left, item(1, 2, "new [X9]")]])
        self.assertEqual(
            [out[k] for k in ("select", "copy", "mixed", "copy_single")], [1, 1, 0, 2]
        )


if __name__ == "__main__":
    unittest.main()
