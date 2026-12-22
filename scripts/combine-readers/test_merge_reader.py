import unittest

from merge_reader import Signal, choose, signal
from owner_rank import Side

EMPTY = Signal(0, 0, 0, False)


class Tests(unittest.TestCase):
    def test_weak_is_not_a_bid(self):
        weak = signal(Side(0, 0, 0, 0), Side(1, 1, 1, 1))
        self.assertFalse(weak.qualifies)
        self.assertEqual(self.buy(old=weak)[:2], ([], []))
        self.assertEqual(self.buy(old=weak, arm="same_threshold")[:2], (["r"], ["old"]))

    def buy(
        self,
        role="unknown",
        old=EMPTY,
        arm="combined",
        spare=0,
        spent=0,
        pin=False,
        fee=6,
        limit=8,
    ):
        entries = {"old": old, "r": Signal(1, 3, 3, True), "l": Signal(3, 1, 1, True)}
        return choose(
            arm,
            role,
            entries,
            {"r", "l"},
            {"old"},
            {"old"} if pin else set(),
            {"r": fee, "l": fee, "old": 6},
            spare,
            spent,
            {"r"},
            {"l": 3, "r": 2, "old": 0},
            {"r": 4},
            limit,
        )

    def test_tie_only(self):
        self.assertEqual(self.buy("user")[0], ["l"])
        self.assertEqual(self.buy("reply")[0], ["r"])
        self.assertEqual(self.buy("user", arm="no_tie")[0], ["r"])
        self.assertEqual(self.buy("unknown", arm="no_boost")[0], ["l"])
        self.assertEqual(self.buy("user", arm="require_guided")[0], ["r"])

    def test_charges(self):
        for limit in range(4, 10):
            for spent in range(limit + 1):
                for spare in (0, 5, 6):
                    for pin in (False, True):
                        take, drop, _ = self.buy(
                            spare=spare, spent=spent, pin=pin, limit=limit
                        )
                        self.assertEqual(
                            bool(take), spent + 6 <= limit and (not pin or spare >= 6)
                        )
                        self.assertEqual(bool(drop), bool(take) and spare < 6)

    def test_parent_alone_protects(self):
        self.assertEqual(self.buy(old=Signal(1, 0, 0, False))[:2], ([], []))

    def test_margin_and_rollback(self):
        sig = {k: Signal(0, 0, 0, False) for k in "ab"}
        sig.update(x=Signal(0, 2, 2, True), y=Signal(0, 2, 2, True))
        take, drop, _ = choose(
            "combined",
            "unknown",
            sig,
            set("xy"),
            set("ab"),
            set(),
            {"a": 3, "b": 3, "x": 6, "y": 3},
            0,
            0,
            set(),
            {"a": 1, "b": 2, "x": 4, "y": 3},
            {},
        )
        self.assertEqual((take, drop), (["y"], ["a"]))

    def test_shared_cap(self):
        self.assertEqual(self.buy(arm="compact", spent=1995, limit=8000)[:2], ([], []))
        self.assertEqual(self.buy(arm="compact", spent=1994, limit=8000)[0], ["r"])
