import unittest

from competing import extract, rivals, visible, warning
from competing_audit import interval
from competing_guard import competing_counts, deadline
from epoch_trial import fit
from temporal_packets import pack


class TestCompeting(unittest.TestCase):
    def setUp(self):
        self.ref = "submit design sketches for the winter exhibition"
        self.a = "I aim to submit 3 design sketches for the winter exhibition by March 5, 2025."
        self.b = (
            "I plan to submit 6 design sketches for the winter exhibition by April 17."
        )
        self.raw = {21: self.a, 38: self.b}
        self.items = list(extract(self.raw, [38, 21]))

    def test_identity_order(self):
        pair = rivals(self.ref, self.items)
        self.assertEqual({x["turn"] for x in pair}, {21, 38})
        self.assertEqual(pair, rivals(self.ref, list(reversed(self.items))))
        self.assertIn("3", self.items[0]["quote"])
        self.assertNotIn("3", self.items[0]["text"])
        self.assertIn("April 17", self.items[1]["quote"])
        self.assertEqual(warning([[], []]), "")
        self.assertIn("second", warning([[], pair]))

    def test_duplicate_and_unrelated(self):
        a = self.items[0]
        self.assertEqual(rivals(self.ref, [a, a | {"turn": 99}]), [])
        self.assertEqual(rivals(self.ref, [a, self.items[1] | {"turn": 21}]), [])
        self.assertEqual(rivals("design", self.items), [])
        self.assertEqual(rivals("watch the basketball tournament", self.items), [])
        self.assertFalse(list(extract({1: "I aim to submit sketches."}, [1])))

    def test_ambiguous_counts(self):
        pair = competing_counts(self.ref, self.items)
        self.assertEqual(set(pair), {21, 38})
        for prefix in ("first", "latest", "6", "three"):
            self.assertIsNone(competing_counts(prefix + " " + self.ref, self.items))
        for replacement in (
            self.b.replace("6", "3"),
            self.b.replace("April 17", "March 5"),
            self.b.replace("sketches", "posters"),
            self.b.replace("6", "0"),
            self.b.replace("plan", "no longer plan"),
            self.b.replace("April 17", "April 33"),
        ):
            other = list(extract({21: self.a, 38: replacement}, [21, 38]))
            self.assertIsNone(competing_counts(self.ref, other))

    def test_deadline(self):
        self.assertEqual(deadline("due on September 1st"), (None, 9, 1))
        self.assertEqual(deadline("deadline is 2024-02-29"), (2024, 2, 29))
        self.assertEqual(deadline("by Feb. 29"), (None, 2, 29))
        for invalid in (
            "by 2025-02-29",
            "by June 31",
            "sent on April 1",
            "by March 5 or by April 1",
            "never due on May 1",
        ):
            self.assertIsNone(deadline(invalid))

    def test_budget(self):
        raw = {
            i: "design sketches exhibition " + ("x" * 965) for i in range(1, 21)
        } | self.raw
        args = self.ref, list(range(1, 21)), [], [], raw
        pool, ids = pack(*args, extras=[21, 38])
        self.assertFalse({21, 38} <= set(ids))
        text, kept = pack(*args, extras=[21, 38], reserved={21, 38})
        self.assertTrue({21, 38} <= set(kept))
        pair = rivals(self.ref, self.items)
        out = fit(text, warning([pair]), {21, 38})
        self.assertNotEqual(out, text)
        self.assertTrue(visible(out, pair))
        self.assertLessEqual(len(out), 16000)
        self.assertEqual(kept, sorted(set(kept)))
        self.assertFalse(visible(pool, pair))
        self.assertEqual(pack(*args, extras=[21, 38], reserved=set()), (pool, ids))

    def test_paired(self):
        a = {"case-1": 0, "case-2": 1}
        b = {"case-1": 1, "case-2": 0}
        self.assertEqual(
            interval(a, b), {"n": 2, "wins": 1, "losses": 1, "low_pp": 0, "high_pp": 0}
        )
