"""Check provenance, exact costs and source-local extraction on invented examples."""

import json
import unittest

from read_slot import words

from grade_spans import delivered, targets, verify
from span_index import Index, boundaries, excerpt


class Spans(unittest.TestCase):
    def test_offsets(self):
        s = "  🚲 cost $4.50.\n\n“The bike works!”\nNo pickup yet"
        parts = [s[l:r].strip() for l, r in boundaries(s)]
        self.assertEqual(
            parts, ["🚲 cost $4.50.", "“The bike works!”", "No pickup yet"]
        )
        self.assertEqual(list(boundaries(" \n   ")), [])

    def test_excerpt(self):
        row = ["a", "assistant", 5, "🌙 in July. Later."]
        data = excerpt(row, "u", 0, 10)
        self.assertEqual(
            json.loads(data), ["a", "assistant", 5, "u", 0, 10, "🌙 in July."]
        )
        self.assertGreater(len(data), len(data.decode()))
        with self.assertRaises(AssertionError):
            excerpt(row, "u", -1, 1)

    def test_locality(self):
        slots = [("a", 3, 9), ("b", 10, 14)]
        self.assertFalse(delivered(slots, set(), {"b": (3, 9), "a": (4, 10)}))
        self.assertFalse(delivered(slots, set(), {"a": (3, 8)}))
        self.assertTrue(delivered(slots, {"b"}, {}))
        self.assertTrue(delivered(slots, set(), {"a": (3, 9)}))

    def test_targets(self):
        q = {
            "question": "After 5 days?",
            "rubric": ["5 days, 3 hours and 4 weeks. This is the blue bicycle."],
        }
        docs = {
            "u": {"content": "3 hours"},
            "a": {"content": "5 days, 3 hours and 4 weeks. This is the blue bicycle."},
        }
        panel = targets([("sample", q)], {"u", "a"}, docs, {"a": "u"})
        self.assertEqual(len(panel["sample", "literal"]), 1)
        self.assertIn(("is", "the", "blue", "bicycle"), panel["sample", "phrase"])

    def example(self):
        rows = {
            "u": ["u", "user", 5, "Picked up?"],
            "a": [
                "a",
                "assistant",
                6,
                "left " * 40 + ".\nA. Bike repair. B. " + "right " * 40,
            ],
        }
        return Index(rows, {"a": "u"})

    def test_charging(self):
        idx = self.example()
        q = words("bike")
        full = sum(idx.price.values())
        args = (q, idx.lookup(q), ["u", "a"], ["a"], {"a": 1}, ["u"])
        p = idx.select(*args, full)
        self.assertEqual(p["protected"]["opened"], ["u", "a"])
        self.assertEqual(p["preview"]["opened"], ["u"])
        self.assertEqual(len(p["preview"]["spans"]), 1)
        fee = p["preview"]["preview"]
        self.assertGreater(p["neighbors"]["preview"], fee)
        for delta in (-1, 0, 1):
            row = idx.select(*args, full + fee + delta)["preview"]
            opened, partial = verify(
                row, idx.records, idx.parents, idx.price, full + fee + delta
            )
            self.assertEqual("a" in opened, delta >= 0)
            self.assertIn("a", partial)
            self.assertEqual(
                row["bytes"], fee + idx.price["u"] + int(delta >= 0) * idx.price["a"]
            )

    def test_no_support(self):
        idx = self.example()
        q = words("boat")
        packets = idx.select(q, idx.lookup(q), ["u", "a"], ["a"], {"a": 1}, ["u"], 2048)
        self.assertTrue(all(row == packets["protected"] for row in packets.values()))

    def test_malformed(self):
        idx = self.example()
        row = {"opened": ["u"], "spans": [["a", 0, 20]], "bytes": 0, "preview": 0}
        with self.assertRaises(AssertionError):
            verify(row, idx.records, idx.parents, idx.price, 512)
        with self.assertRaises(AssertionError):
            Index(idx.records, {"a": "wrong"})

    def test_same_words(self):
        rows = {
            "u": ["u", "user", 1, ""],
            "a": ["a", "assistant", 2, "Bike repair now. Bike. Bike. " + "Later " * 30],
        }
        idx = Index(rows, {"a": "u"})
        q = words("bike")
        p = idx.select(q, idx.lookup(q), ["u", "a"], ["a"], {"a": 1}, ["u"], 1024)
        self.assertEqual(p["preview"]["spans"], [["a", 16, 22]])

    def test_followup(self):
        from extra import expand

        idx = self.example()
        query = words("bike")
        full = sum(idx.price.values())
        arms = idx.select(
            query, idx.lookup(query), ["u", "a"], ["a"], {"a": 1}, ["u"], full - 1
        )
        extra = idx.price["a"]
        for budget in (extra - 1, extra):
            rows, _ = expand(
                arms, full - 1, budget, idx.records, idx.parents, idx.price
            )
            self.assertEqual(rows["spare"]["opened"], ["u"])
            self.assertEqual(len(rows["spare"]["spans"]), 1)
            self.assertEqual(rows["mixed"]["opened"], rows["full"]["opened"])
            self.assertEqual("a" in rows["mixed"]["opened"], budget == extra)
            self.assertEqual(bool(rows["mixed"]["spans"]), budget < extra)
            self.assertLessEqual(
                rows["mixed"]["bytes"] - rows["protected"]["bytes"], budget
            )
        duplicate, _ = expand(
            dict(
                arms,
                protected={
                    "opened": ["u", "a"],
                    "bytes": full,
                    "preview": 0,
                    "spans": [],
                },
            ),
            full,
            extra,
            idx.records,
            idx.parents,
            idx.price,
        )
        self.assertTrue(all(r == duplicate["protected"] for r in duplicate.values()))

    def test_continue(self):
        from pool_read import read_more

        base = {"opened": ["u"], "bytes": 10, "spans": [], "preview": 0}
        costs = {"u": 10, "a": 20, "v": 6, "b": 6}
        pool = [(1, "u"), (1, "a"), (2, "v"), (2, "b")]
        a = read_more(base, costs, pool, 20, False)
        b = read_more(base, costs, pool, 20, True)
        self.assertEqual(a["opened"], ["u", "a"])
        self.assertEqual(b["opened"], ["u", "v", "b"])
        self.assertEqual(a["bytes"], 30)
        self.assertEqual(b["bytes"], 22)
        self.assertEqual(base["opened"], ["u"])
        with self.assertRaises(AssertionError):
            read_more(base, costs, pool * 2, 20, False)
