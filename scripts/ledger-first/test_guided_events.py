import unittest
from itertools import product

from focus_witness import ask, separate
from guided_events import weights
from guided_observations import agree
from guided_replies import excerpt
from guided_route import time_first
from prewrite import fill
from timeline_axes import keywords


class GuidedTests(unittest.TestCase):
    def test_visible_neighbors(self):
        spans = [
            [0, 5, "green", "O", False, []],
            [6, 10, "bike", "S", False, []],
            [11, 16, "chain", "O", True, []],
            [17, 22, "brake", "S", False, []],
        ]
        query = keywords("bike")
        idf = {word: 1.0 for word in query}
        r = weights(spans, query, idf, neighbor=False)
        self.assertGreater(r[1], 0)
        self.assertEqual(r, [r[1] / 2, r[1], 0, 0])
        self.assertEqual(
            weights(spans, query, idf, neighbor=True), [r[1], r[1], r[1] / 2, 0]
        )
        self.assertEqual(weights(spans, set(), {}, neighbor=True), [0] * 4)
        self.assertEqual(weights([], query, idf, neighbor=True), [])

    def test_fields(self):
        rows = [("a", 8, "X23"), ("b", 8, "X98"), ("c", 9, "X74")]
        self.assertEqual(ask(rows), [2, 3])
        self.assertEqual(ask(rows[:1]), [])
        self.assertEqual(ask([("a", 7, "Y?"), ("b", 8, "Y1")]), [0])
        self.assertEqual(separate([("a", 8, "?")], 1), {})
        with self.assertRaises(ValueError):
            ask([])
        with self.assertRaises(ValueError):
            ask([("a", 9, "XY"), ("b", 7, "Z")])

    def test_disagreement(self):
        left = {"x": {"a"}, "y": {"b"}, "z": {"a", "b"}}
        right = {"u": {"a"}, "v": {"b"}}
        for x, y in product([None, "x", "y", "z"], [None, "u", "v"]):
            expected = {("x", "u"): "a", ("y", "v"): "b"}.get((x, y), "")
            self.assertEqual(agree(left, right, x, y), expected)

    def test_reply_needs_both_ends(self):
        text = "We can send you a receipt tomorrow. The bicycle has a new chain and new brakes."
        docs = {"u1": (1, "", "", text)}
        links = {"u1": "a2"}
        for visible, known in ((set(), links), ({"u1"}, {})):
            self.assertEqual(
                excerpt(docs, visible, known, ["u1"], keywords("bicycle")), ([], 0)
            )
        rows, cost = excerpt(docs, {"u1"}, links, ["u1"], keywords("bicycle"))
        self.assertEqual(len(rows), 1)
        u, a, lo, hi = rows[0]
        self.assertEqual((u, a), ("u1", "a2"))
        self.assertTrue(text[lo:hi].startswith("The bicycle"))
        self.assertEqual(cost, len(f"[assistant a2 replying to u1] {text[lo:hi]}\n"))

    def test_second_page(self):
        bank = {"u1": [[0, 6, "bought"]]}
        args = (bank, [], ["u1"], set(), {})
        for budget in (-1, 16001):
            with self.assertRaises(ValueError):
                fill(*args, budget=budget)
        self.assertEqual(fill(*args, budget=8), ([], 0))
        self.assertEqual(fill(*args, budget=9), ([["u1", 0, 0, 6]], 9))

    def test_author_scope(self):
        self.assertEqual(
            time_first("List what we discussed in chronological order."), "opening"
        )
        self.assertEqual(time_first("What did you suggest for the timeline?"), "paired")
        self.assertEqual(
            time_first("In our chat, list in order the tips you gave."), "paired"
        )
        self.assertEqual(time_first("Could you find my bicycle repair?"), "joint")
