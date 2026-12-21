import unittest

import numpy as np

from before_rank import supported
from recurrence import Index, voting
from return_pack import ordered


class RecurrenceTests(unittest.TestCase):
    def test_reappears_across_speakers(self):
        index = Index(
            [("bicycle", ""), ("lunch", ""), ("", "bicycle"), ("bicycle", "")]
        )
        topic = index.bags[0]
        self.assertEqual(index.previous([3, 0, 1, 2], topic), [(2, 0), (3, 2)])
        self.assertEqual(index.previous([3, 0], topic), [(3, 0)])
        self.assertEqual(index.previous([3, 0], set()), [])

    def test_competing_parents(self):
        index = Index(
            [("lamp", ""), ("window", ""), ("letter", ""), ("lamp window letter", "")]
        )
        self.assertEqual(index.previous(range(4), index.bags[-1]), [(3, 2), (3, 1)])

    def test_expand_only_recurrent(self):
        x = Index([("train", "amber")] * 3 + [("", "oneoff")] + [("train", "")] * 16)
        before, after, topic, count = x.search("train", np.linspace(1, 0.1, 20), 8)
        self.assertEqual(count, 1)
        self.assertIn("amber", topic)
        self.assertNotIn("oneoff", topic)
        self.assertEqual(len(before), len(after))

    def test_no_fake_lexical_match(self):
        np.testing.assert_allclose(
            voting(np.array([0.0, 0.2, 0.2, -1.0])), [0, 1 / 61, 1 / 62, 0]
        )

    def test_partial_tail(self):
        old = {
            "live": 3,
            "clips": {"u1": [], "u3": [], "u5": []},
            "Joint": ["u5", "u1"],
        }
        row = {
            "base": ["u5", "u1", "u3"],
            "expanded": ["u1", "u3", "u5"],
            "flat": ["u3", "u1"],
            "joint": [],
        }
        options = ordered(old, row)
        self.assertEqual(options["previous"], ["u5", "u1", "u3"])
        self.assertEqual(options["guided"], ["u3", "u1", "u5"])

    def test_mixed(self):
        for rule in ("some", "every"):
            self.assertTrue(supported({True}, rule))
            self.assertFalse(supported({False}, rule))
            with self.assertRaises(ValueError):
                supported(set(), rule)
        self.assertTrue(supported({False, True}, "some"))
        self.assertFalse(supported({False, True}, "every"))
        with self.assertRaises(ValueError):
            supported({True}, "unknown")
