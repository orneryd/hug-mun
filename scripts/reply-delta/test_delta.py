import unittest

from delta import continue_pages, pack, select, signal
from grade_delta import audit


class TestDelta(unittest.TestCase):
    def test_partition(self):
        self.assertEqual(
            signal(set("abcde"), set("ab"), set("bcdz"), set("dbz")), (2, 1, 3, 1, 2)
        )
        self.assertEqual(signal(set(), set("ab"), set("bc"), set("bc")), (0,) * 5)

    def test_whole(self):
        fees = {"a": 5, "b": 3, "c": 1, "d": 6, "e": 4}
        self.assertEqual(pack("abcde", fees, 4), list("bc"))
        self.assertEqual(
            continue_pages("abcde", fees, 5), ([["a"], ["b", "c"], ["e"]], ["d"])
        )
        self.assertEqual(continue_pages([], {}, 0), ([], []))

    def test_seen(self):
        from collections import Counter
        from unittest.mock import patch

        rank = {"a": 1, "b": 2, "c": 3, "d": 4, "e": 5}
        fees = dict.fromkeys(rank, 1)
        packet = {"first": ["a"], "more": {"ordinary": ["b"], "direct": ["b"]}}
        with patch("delta.PAGE", 1):
            result, tail = select(
                packet,
                rank,
                fees,
                {"b": "a", "c": "a", "d": "e"},
                {k: set(k) for k in rank},
                {key: set() for key in rank},
                set("cd"),
                Counter(),
            )
        self.assertEqual(result["more"]["delta"], ["c"])
        self.assertEqual(result["more"]["linked"], ["b"])
        self.assertEqual(
            audit(result, tail, fees)["delta"], {"a": 0, "c": 1, "b": 2, "d": 3, "e": 4}
        )
        tail["direct"][0].append(["a"])
        with self.assertRaises(AssertionError):
            audit(result, tail, fees)


class TestLanes(unittest.TestCase):
    def test_conserve(self):
        from lanes import alternatives

        fees = {"a": 4, "b": 2, "c": 3, "d": 2}
        rows = dict(alternatives(list("abcd"), list("dcba"), set("ab"), fees, 6))
        self.assertEqual(rows["direct"], [list("ab"), list("cd")])
        self.assertEqual(rows["balance"], [list("a"), list("cd"), list("b")])
        self.assertEqual(rows["rank"], [list("bd"), list("a"), list("c")])

    def test_one_lane(self):
        from lanes import balance

        self.assertEqual(list(balance("abc", set(), {})), list("abc"))
        self.assertEqual(list(balance([], set(), {})), [])
