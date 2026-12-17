"""Controlled data for the frozen support, packing and comparison contracts."""

import unittest

from clause_distance import distance
from clause_results import paired
from clause_support import adjacent, neighbors, verify
from clauses import LEGEND, attach, encode


def sample(n):
    return [n, 0, "report", "I", "mention", "bike", ""]


class TestClauses(unittest.TestCase):
    def test_verbatim_and_escaping(self):
        records = [sample(2), sample(7)]
        quotes = ["He said “fix it”.\n\\[1,2]", '{"text":"雪"}']
        body, idx = attach(records, quotes, "Where?")
        self.assertEqual(idx, [0, 1])
        self.assertEqual(
            verify(records, quotes, body, idx),
            [records[i] + [quotes[i]] for i in range(2)],
        )
        self.assertEqual(records, [sample(2), sample(7)])
        self.assertEqual(attach([], [], ""), (LEGEND, []))

    def test_exact_boundary(self):
        records = [sample(1)]
        b, _ = attach(records, ["text"], "")
        self.assertEqual(attach(records, ["text"], "", len(b)), (b, [0]))
        self.assertEqual(
            attach(records, ["text"], "", len(b) - 1), (LEGEND + encode(records[0]), [])
        )
        with self.assertRaises(AssertionError):
            attach(records, ["text"], "", 1)
        with self.assertRaises(AssertionError):
            attach(records * 2, ["text"] * 2, "")
        with self.assertRaises(AssertionError):
            attach(records, [" "], "")

    def test_priority_preserves_source_order(self):
        rows = [sample(1), sample(2), sample(3)]
        rows[2][-1] = "91"
        q = ["word", "bike", "paid"]
        full, _ = attach(rows, q, "bike")
        short, selected = attach(rows, q, "bike", len(full) - 1)
        self.assertEqual(selected, [1, 2])
        self.assertEqual(verify(rows, q, short, selected)[0], rows[0])
        q = ["x" * 20000, "bike", "paid"]
        _, chosen = attach(rows, q, "bike")
        self.assertEqual(chosen, [1, 2])

    def test_neighbors_are_private_to_one_turn(self):
        source = {1: "abc", 2: "xyz"}
        index = {(k, n): {"stop": n + 1} for k in source for n in range(3)}
        links = neighbors(index)
        self.assertEqual(links[1, 2], [(1, 1)])
        rows = [sample(1), [1, 2, *sample(1)[2:]]]
        body, chosen = attach(rows, ["a", "c"], "")
        extra, spans = adjacent(body, rows, chosen, links, index, source)
        self.assertEqual(spans, [[1, 1, "b"]])
        self.assertTrue(extra.startswith(body))
        self.assertEqual(
            adjacent(body, rows, chosen, links, index, source, len(extra) - 1),
            (body, []),
        )

    def test_required_radius(self):
        spans = {1: [(0, "1 coin"), (6, "2 bags"), (12, "3 cartons")], 2: [(0, "4")]}
        self.assertEqual(distance({1, 3}, spans, {(1, 0)}), 2)
        self.assertEqual(distance({1, 3}, spans, {(1, 6)}), 1)
        self.assertIsNone(distance({4}, spans, {(1, 6)}))

    def test_match_by_case(self):
        good = {"credit": 1.0, "judge_stop": "stop"}
        mid = {"credit": 0.5, "judge_stop": "stop"}
        invalid = {"credit": None, "judge_stop": "length"}
        examples = [(good, mid), (mid, good), (mid, mid), (invalid, mid)]
        table = {
            f"test-01-{i}": {"clauses": a, "hybrid": b}
            for i, (a, b) in enumerate(examples)
        }
        self.assertEqual(
            paired(table, "hybrid"),
            {
                "n": 3,
                "wins": 1,
                "ties": 1,
                "losses": 1,
                "delta": 0.0,
                "interval_pp": [0, 0],
            },
        )


if __name__ == "__main__":
    unittest.main()
