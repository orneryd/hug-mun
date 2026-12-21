import unittest
from typing import ClassVar

from possible import observed


class TestConsequences(unittest.TestCase):
    items: ClassVar = {0: {"place": "A"}, 1: {"place": "A"}, 2: {"place": "B"}}

    def test_shared_presence_with_ambiguous_identity(self):
        histories = [
            {0: (a, 5, 0), 1: (b, 5, 0), 2: ("z", 5, 0)}
            for a, b in [("x", "y"), ("y", "x")]
        ]
        both = {"x", "y"}
        self.assertEqual(observed(self.items, histories, 0), (both, {5}, both, both))

    def test_overlapping_windows_do_not_imply_meeting(self):
        histories = [{0: ("x", a, 0), 1: ("y", b, 0)} for a, b in [(4, 5), (5, 4)]]
        self.assertEqual(
            observed(self.items, histories, 0), ({"x"}, {4, 5}, {"x"}, {"x"})
        )

    def test_missing_identity_and_conflict(self):
        histories = [{0: (v, 1, 0)} for v in ("x", "y")]
        self.assertEqual(observed(self.items, histories, 0)[2], set())
        self.assertEqual(observed(self.items, [], 0), (set(), set(), set(), set()))
