import unittest

from answer_spans import allocate, choose, select, window
from answer_spans_police import subsets
from intact_replies import price


class AnswerSpans(unittest.TestCase):
    def test_clamp(self):
        self.assertEqual(window("x" * 450, 1, 25), (0, 25))
        self.assertEqual(window("x" * 450, 449, 420), (30, 450))
        for n in (24, 421):
            with self.assertRaises(ValueError):
                window("x" * 450, 120, n)

    def test_allocate(self):
        self.assertEqual(allocate([25, 100], [4, 1], 90), [25, 65])
        self.assertEqual(allocate([40, 40], [1, 1], 51), [26, 25])
        for n in (49, 81):
            with self.assertRaises(ValueError):
                allocate([40, 40], [1, 2], n)
        self.assertEqual(allocate([], [], 0), [])

    def test_prior(self):
        text = "The repairs involved the bicycle chain. The invoice eventually came to $125."
        centers, _ = choose(text, set(), {"bicycl"}, [1], (0, 30))
        self.assertEqual(centers, [15, text.index("$") + 2])
        self.assertEqual(choose(text, set(), {"missing"}, [1], (0, 30))[0], [15, 15])

    def test_link(self):
        docs = {
            "u1": (
                1,
                2,
                "bicycle",
                "The bicycle repair cost was $530 last year. More information follows.",
            )
        }
        args = ([["u1", 1, 0, 7]], [["u1", "a2", 0, 30]], "How much was the bicycle?")
        for links in ({}, {"u1": "a3"}):
            with self.assertRaises(ValueError):
                select(docs, links, *args)
        packets = select(docs, {"u1": "a2"}, *args)
        self.assertEqual(len(packets), 6)
        for rows in packets.values():
            self.assertEqual(rows[0][:2], ["u1", "a2"])
            self.assertEqual(price(rows[0]), price(args[1][0]))

    def test_updates(self):
        items = {1: {"received": 5}}
        data = [("a", 0), ("a", 8), ("a", 9)]
        self.assertEqual([x for x, _ in subsets(items, data)], [(), (8,), (9,), (8, 9)])
        with self.assertRaises(AssertionError):
            list(subsets(items, data + [("b", 10)]))
