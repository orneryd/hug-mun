import unittest

import numpy as np

from clips import field_page, pack, visible
from conflicts import distinct, reason
from paths import diversify, quote, rerank
from reports import mask


def example(src, lo, hi, a, b, text):
    return (src, lo, hi, "calendar", "?-06-11", [], True, [], a, b, text[lo:hi])


class Checks(unittest.TestCase):
    def test_separate_fields(self):
        text = "Éva: 11 June. Jo: 20 July."
        rows = [example("a", 5, 7, 0, 13, text), example("a", 18, 20, 14, 26, text)]
        page = field_page(text, rows, ["challenge"], 4)
        self.assertEqual(page["excerpts"], [(5, 7, "11"), (18, 20, "20")])
        self.assertEqual(page["disputes"], ["challenge"])
        self.assertTrue(
            all(
                r["context_missing"]
                and r["qualified"]
                and r["missing_year"]
                and r["visible"]
                for r in page["rows"]
            )
        )
        self.assertIsNone(page["decision"])
        short = field_page(text, rows, [], 3)
        self.assertIsNone(short["rows"][1]["value"])
        self.assertEqual(short["rows"][1]["span"], [18, 20])
        self.assertTrue(short["rows"][1]["context_missing"])

    def test_invalid_provenance(self):
        row = example("a", 0, 1, 0, 2, "ab")
        with self.assertRaises(ValueError):
            pack("cb", [row])
        with self.assertRaises(ValueError):
            pack("ab", [row, example("b", 0, 1, 0, 1, "ab")])
        with self.assertRaises(ValueError):
            pack("ab", [row], 0)

    def test_capacity(self):
        text = "abcdefghij"
        for cap in range(1, 11):
            for x in range(10):
                rows = [
                    example("a", x, x + 1, 0, 10, text),
                    example("a", 3, 5, 0, 7, text),
                ]
                intervals = pack(text, rows, cap, True)
                self.assertLessEqual(sum(b - a for a, b in intervals), cap)
                self.assertTrue(visible(intervals, x, x + 1))
                if cap >= 3:
                    self.assertTrue(visible(intervals, 3, 5))

    def test_no_action(self):
        text = "Blue van."
        self.assertEqual(quote(text, [], -1, 0, "bare"), (0, 0, None))
        self.assertEqual(quote(text, [], -1, 0, "context"), (0, len(text), None))
        excerpt, _, cost = mask(text, [], [(0, 1), (4, 6)])
        self.assertEqual(len(excerpt), len(text))
        self.assertEqual(cost, 3)
        self.assertNotIn("Blue", excerpt)

    def test_exact_greedy(self):
        rng = np.random.default_rng(21)
        for n in [24, 25, 95, 96, 111, 700]:
            order = rng.permutation(n)
            topics = [set(rng.choice(100, 4).tolist()) for _ in range(n)]
            episode = rng.integers(0, 20, size=n)
            base, priority = rerank(order, rng.integers(0, 6, size=n))
            result = diversify(base, priority, topics, episode)
            prefix = list(order[:24])
            remaining = list(base[24:])
            for _ in range(24, min(n, 96)):
                seen = set().union(*(topics[j] for j in prefix))
                freq = np.bincount(episode[prefix], minlength=n)
                next_id = max(
                    remaining,
                    key=lambda j: (
                        priority[j]
                        * (
                            1
                            + 0.25 * len(topics[j] - seen) / len(topics[j])
                            + 0.25 / (1 + freq[episode[j]])
                        )
                    ),
                )
                prefix.append(next_id)
                remaining.remove(next_id)
            self.assertEqual(result.tolist(), prefix + remaining)

    def test_distinct_sources(self):
        self.assertEqual(distinct([{1, 2}, {1}]), 2)
        self.assertEqual(reason([{1}, set()]), "no_lexical_match")
        self.assertEqual(reason([{1}, {1}]), "shared_source_required")
        self.assertEqual(reason([{2}, {1}]), "receipt_order")
        self.assertEqual(reason([{1}, {2}]), "complete")
