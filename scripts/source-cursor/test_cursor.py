"""Adversarial wire cases without benchmark examples or answers."""

import json
import unittest

from cursor import directory, load_directory, pack, protected, requests, schedule, wire
from grade_cursor import verify
from incident_cursor import deliver


def sample(*texts):
    records = [
        [i, "user" if i % 2 else "assistant", "09:10", text]
        for i, text in enumerate(texts, start=1)
    ]
    return {r[0]: (r, wire(r)) for r in records}


class Delivery(unittest.TestCase):
    def test_header(self):
        rows = [["α", 0, 1, 2, 0], ["β", 1, 3, None, 4], ["α", 2, 4, 5, 7]]
        full = directory(rows, 400)
        self.assertEqual(load_directory(full), rows)
        self.assertEqual(directory(rows, len(full)), full)
        self.assertEqual(load_directory(directory(rows, len(full) - 1)), rows[:2])
        empty = directory([], 100)
        self.assertEqual(load_directory(directory(rows, len(empty))), [])
        with self.assertRaises(ValueError):
            directory(rows, len(empty) - 1)

    def test_bad_reference(self):
        for rows in (
            [[1, 0, 1, 1, 0]],
            [[1, 2, 1, 2, 0]],
            [[1, 0, 1, 2, 0], [2, 1, 3, 2, 0]],
        ):
            with self.assertRaises(ValueError):
                load_directory(directory(rows, 300))

    def test_no_credit_from_header(self):
        rows = [[1, 0, 1, 2, 0]]
        bank = sample("🙂" * 400, "é" * 800)
        result = requests(rows, bank, "Your answer?", 512)
        self.assertTrue(result["reply"])
        self.assertEqual(result["refs"], 1)
        for arm, v in result["arms"].items():
            self.assertEqual(v["opened"], [])
            self.assertEqual(v["charged"], v["header"])
            self.assertEqual(bool(v["header"]), arm in ("event", "directory"))

    def test_no_partial_delivery(self):
        bank = sample('🌒"\n', "a" * 300, "extra")
        cost = sum(len(bank[k][1]) for k in (1, 2))
        queue = [(1, 2), (3,)]
        self.assertEqual(pack(bank, queue, cost)["opened"], [1, 2])
        self.assertEqual(pack(bank, queue, cost - 1)["opened"], [3])
        self.assertEqual(pack(bank, [(1,), (2,)], cost - 1)["opened"], [1])
        with self.assertRaises(ValueError):
            pack(bank, queue, 1, b"xx")

    def test_alias(self):
        bank = sample("🌔" * 80, "🌔" * 80, "🌔" * 80 + "!")
        docs = {
            i: {"role": r[1], "time_anchor": r[2], "content": r[3]}
            for i, (r, _) in bank.items()
        }
        prices = {i: len(p) for i, (_, p) in bank.items()}
        cost = prices[1] + len(wire([2, "assistant", "09:10", ["repeat", 1]]))
        queue = [(1,), (2,), (3,)]
        result = pack(bank, queue, cost, reuse=True)
        self.assertEqual(result["repeated"], 1)
        self.assertEqual(verify(result, docs, prices, cost, "reuse"), {1, 2})
        self.assertEqual(pack(bank, queue, cost - 1, reuse=True)["opened"], [1])
        self.assertEqual(pack(bank, queue, 4000, reuse=True)["repeated"], 1)
        with self.assertRaises(ValueError):
            pack(bank, [(1,), (1,)], 4000, reuse=True)

    def test_protect(self):
        bank = sample("a", "b", "c" * 100, "d", "e", "f")
        pairs = [(1, 2), (3, 4), (5, 6)]
        priced = [(5,), (3,), (2,), (1,), (6,), (4,)]
        cost = len(bank[1][1]) + len(bank[2][1])
        self.assertEqual(protected(bank, pairs, priced, cost - 1), priced)
        self.assertEqual(
            protected(bank, pairs, priced, 2 * cost), [(1, 2), (5,), (3,), (6,), (4,)]
        )
        for budget in range(401):
            jobs = protected(bank, pairs, priced, budget)
            self.assertEqual(sorted(i for g in jobs for i in g), list(bank))
            got = pack(bank, jobs, budget)
            self.assertLessEqual(got["charged"], budget)
            if budget >= cost:
                self.assertEqual(got["opened"][:2], [1, 2])

    def test_size(self):
        rows = [[1, i, 2 * i + 1, 2 * i + 2, 0] for i in range(4)]
        bank = sample(*(["x"] * 6 + ["z" * 300, "r"]))
        self.assertEqual(schedule(rows, "size", False, bank)[-1], (7,))
        self.assertEqual(schedule(rows, "author", False)[-1], (8,))

    def test_empty_and_overflow(self):
        raw = {"s": {"text": "é", "received": 0, "source": "x"}}
        r = {
            "source": "s",
            "conditional": [],
            "open": [],
            "undated": [],
            "reads": {"graph": []},
        }
        payload, overflow = deliver(raw, r, 512, "index")
        self.assertFalse(overflow)
        seed, empty = payload.splitlines()
        self.assertEqual(json.loads(empty), ["index", []])
        self.assertEqual(
            deliver(raw, r, len(payload) - 1, "index"), (seed + b"\n", True)
        )

    def test_shortest_controls(self):
        bank = sample("longer", "x", "y", "z", "b", "d", "h", "i")
        rows = [[1, i, 2 * i + 1, 2 * i + 2, 0] for i in (3, 1, 2, 0)]
        for i, row in enumerate(rows):
            row[1] = i
        results = requests(rows, bank, "Where?", 1024)["arms"]
        # Five extra text bytes exactly balance the longer role name.
        self.assertEqual(len(bank[1][1]), len(bank[2][1]))
        self.assertEqual(results["shortest"]["opened"], [3, 5, 7, 1, 2, 4, 6, 8])
        self.assertEqual(results["top_shortest"]["opened"], [7, 8, 3, 4, 5, 6, 1, 2])
