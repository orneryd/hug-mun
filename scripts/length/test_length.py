import unittest

from controls import shorten
from compare import channels, choose


class LengthTests(unittest.TestCase):
    def test_seeds_and_positions(self):
        samples = shorten("a b c d e f", "a c e", "500K", 4)
        self.assertEqual(samples, ["a b c", "b c f", "a c e", "a d e"])
        self.assertEqual(shorten("a a b", "a a b", "1M", 0), ["a a b"]*4)
        for event in ("", "a b"):
            with self.assertRaises(ValueError):
                shorten("a", event, "500K", 1)

    def test_joint_cap_and_packing(self):
        prior = ([0, 1], [2], [[0], [3]])
        new = [[4, 5], [2], [], [3, 4]]
        keyword, unions, matched = channels(prior, new, 6)
        self.assertEqual(keyword[2], [4, 5])
        self.assertEqual(unions[2], [0, 4, 2, 1, 5])
        self.assertEqual(matched[2], [0, 4, 2])
        self.assertEqual([len(x) for x in matched], [3]*6)
        f = dict(costs=[9000, 12000, 10000, 8500, 15000, 1000], lengths=[3, 3])
        r = dict(controls=new, order=[3, 4, 1, 0, 2])
        plans = choose(prior, r, f)
        self.assertEqual(plans["event"]["ranked_only"], [0, 3])
        self.assertEqual(plans["prefix"]["ranked_only"], [4])
        with self.assertRaises(ValueError):
            choose(prior, dict(r, order=r["order"]+[5]), f)

    def test_bad_inputs(self):
        for bad in ([-1], [6], [0, 0], [True]):
            with self.assertRaises(ValueError):
                channels(([], [], [[], []]), [bad, [], [], []], 6)
        with self.assertRaises(ValueError):
            channels(([], [], [[], []]), [[], []], 6)
