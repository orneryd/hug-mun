import unittest
from itertools import product

from action_date import features, route
from neighbor_trial import proof


class ActionTest(unittest.TestCase):
    def test_examples(self):
        orig = "I originally scheduled my first violin lesson"
        update = "was it moved to Friday"
        for left, right, k, expected in [
            (orig, update, 3, "clarify"),
            (orig, "was it cancelled", 3, "separate"),
            (orig, "was the concert moved to Friday", 3, "separate"),
            (orig, "was it not moved to Friday", 3, "skip"),
            ("my original lesson", update, 4, "retain"),
            ("I booked my haircut", "it started", 3, "separate"),
            ("I started studying for my exam", "it took place", 4, "separate"),
            ("I paid for the tour", "it started", 4, "separate"),
            ("I attended the wedding", "it ended", 1, "separate"),
            ("I registered for the race", "it finished", 4, "separate"),
        ]:
            self.assertEqual(route(features(left, right, k, 1, True, False)), expected)
        for n, lead, existing in [
            (2, True, False),
            (1, False, False),
            (1, True, True),
            (0, False, False),
        ]:
            self.assertEqual(
                route(features(orig, update, 3, n, lead, existing)), "skip"
            )

    def test_lean(self):
        xs = []
        for count, k, mask in product(range(3), range(6), range(64)):
            x = {"candidates": count, "requested": k}
            x.update(
                {
                    name: bool(mask & 1 << i)
                    for i, name in enumerate(
                        (
                            "nominated",
                            "accepted",
                            "linkedAction",
                            "originalPlan",
                            "replacement",
                            "uncertain",
                        )
                    )
                }
            )
            xs.append(x)
            if route(x) == "clarify":
                self.assertEqual((count, k, mask), (1, 3, 25))
        self.assertEqual(proof("ActionDate", xs), list(map(route, xs)))
