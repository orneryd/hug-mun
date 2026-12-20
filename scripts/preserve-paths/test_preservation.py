import unittest
from itertools import product

from reading import HEADER
from repeat import unpack

from protect import features, minimal, reserve_shortest, trim, widen
from reports import decode, evaluator, fit, parallel, projection, sufficient


def setup(terms):
    bank = {}
    pool = {}
    texts = {}
    for k, v in terms.items():
        bank[k] = []
        for i, t in enumerate(v):
            bank[k].append([0, len(t), t])
            pool[k, i] = [k, i, 0, len(t)]
            texts[k, i] = t
    return bank, pool, texts


class Packing(unittest.TestCase):
    def test_short_representative(self):
        bank, pool, text = setup({"u1": ["tiny", "large " * 80], "u2": ["important"]})
        old = {"mode": "lines", "rows": [pool["u1", 0], pool["u2", 0]], "new": []}
        lock = {("u2", 0)}
        data = (pool, text, list(pool), lock, set(), set())
        path = {"joint": [], "flat": []}
        limit = len(HEADER["lines"]) + 15
        self.assertEqual(minimal(bank, old, path, data, "Pair", limit)[1], 2)
        page, step = minimal(bank, old, path, data, "Pair", limit, True)
        self.assertEqual(step, 0)
        self.assertEqual(unpack(bank, page)[0], limit)
        self.assertEqual(page["rows"], old["rows"])
        self.assertEqual(minimal(bank, old, path, data, "Pair", limit - 1, True)[1], 2)

    def test_original_full_source_and_missing(self):
        self.assertEqual(
            reserve_shortest({("u1", 0): "abc", ("u1", 1): "ab"}, set(), {"u1"}),
            {("u1", 1)},
        )
        with self.assertRaises(ValueError):
            reserve_shortest({}, set(), {"u1"})
        old = {"rows": [["u1", 0, 1, 2]]}
        new = {"rows": [["u1", 1, 0, 4]]}
        extra = {"rows": [["u1", 0, 0, 5], ["u2", 0, 0, 9], ["u1", 3, 0, 3]]}
        self.assertEqual(
            widen(old, new, extra)["rows"], new["rows"] + [extra["rows"][2]]
        )

    def test_repeated_text_cost(self):
        for words in product(("alpha", "b" * 180), repeat=4):
            bank, pool, text = setup({"u1": words[:2], "u2": words[2:]})
            for limit in (90, 270, 370, 1000):
                out = trim(pool, text, list(pool), {("u2", 0)}, {"u1", "u2"}, limit)
                if out is None:
                    continue
                page, cost = out
                self.assertIn(pool["u2", 0], page["rows"])
                self.assertEqual({r[0] for r in page["rows"]}, set(bank))
                self.assertEqual(cost, unpack(bank, page)[0])
                self.assertLessEqual(cost, limit)

    def test_one_source_and_caution(self):
        bank, pool, _ = setup(
            {"u1": ["red repair", "before noon"], "u2": ["new receipt"]}
        )
        old = {"rows": list(pool.values())}
        _, _, _, fixed, guard, sole = features(
            bank,
            {"u1": [[], []], "u2": [[1]]},
            old,
            old,
            {"joint": [], "flat": []},
            [{"red", "repair"}],
        )
        self.assertEqual(fixed, {("u1", 1), ("u2", 0)})
        self.assertEqual(guard, sole)
        self.assertEqual(sole, {("u1", 0)})


class Certificates(unittest.TestCase):
    def test_removal_order(self):
        def solve(keys):
            return {1} if keys & {3, 4} else {1, 2}

        self.assertEqual(parallel([1, 2, 3, 4], solve), [1, 2])
        self.assertEqual(sufficient([1, 2, 3, 4], solve), [1, 2, 3])
        self.assertEqual(sufficient([1], solve), [1])

    def test_constraints(self):
        f = evaluator(
            {1: [("x", 1, 0), ("y", 1, 0)], 2: [("x", 2, 0)]}, {(1, 2, 1, 2)}, 1
        )
        self.assertEqual(f(frozenset([1, 2])), {"y"})
        self.assertEqual(f(frozenset([1])), {"x", "y"})
        with self.assertRaises(ValueError):
            evaluator({1: []}, set(), 1)(frozenset([1]))

    def test_preserve_unknown(self):
        row = {"place": "A", "lo": 0, "hi": 8, "pattern": "A????"}
        self.assertEqual(decode(projection(row)), row)
        self.assertEqual(fit([1, 2, 3], {1: 2, 2: 3, 3: 1}, 3), ([1, 3], 3))
