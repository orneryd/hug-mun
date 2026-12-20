import itertools
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from layout_audit import compare, losses
from layout_call import invoke
from layout_judge import Evaluator, payload
from layout_parent import prepare, search
from layout_reader import SPLITS, body, sampling
from layout_reports import readings, tests, vote
from layout_select import accept
from reader import digest


class LayoutTests(unittest.TestCase):
    def test_selection(self):
        for n in range(5):
            for k in range(7):
                self.assertEqual(accept(k, n), k if 1 <= k <= n else 0)
                self.assertEqual(accept(k, n, False), 0)
        self.assertEqual(accept(-1, 3), 0)

    def test_gates(self):
        rows = [("a", 1, 3, False), ("a", 1, 3, False), ("b", 2, 3, False)]
        for r in itertools.permutations(rows):
            self.assertEqual(vote(readings(r, 1, 2)), 3)
        for extra in [("a", 2, 5, False), ("a", 2, 3, True)]:
            self.assertEqual(vote(readings([*rows, extra], 1, 2)), 0)
        self.assertEqual(vote(readings(rows, 2, 2)), 0)
        self.assertEqual(vote(readings(rows, 1, 1)), 0)
        self.assertEqual(vote(readings([*rows, ("a", 3, 4, True)], 1, 2)), 3)
        for size in range(4):
            for values in itertools.product(range(1, 5), repeat=size):
                self.assertEqual(
                    vote(values), next((v for v in values if values.count(v) >= 2), 0)
                )

    def test_indistinguishable(self):
        worlds = [{1: (v, 0, 0)} for v in ("t", "v", "w")]
        self.assertEqual(tests(worlds, {"t": "BA", "v": "AA", "w": "AB"}), {})
        self.assertEqual(tests(worlds, {"t": "BA", "v": "AA", "w": "AC"}), {})
        self.assertEqual(tests(worlds, {"t": "BA", "v": "AB", "w": "AC"})[1][0], 1)

    def test_hash_sample(self):
        names = [
            f"{s}-{c:02}-{i}"
            for s in SPLITS
            for c in range(1, 11)
            for i in range(1, 21)
        ]
        picks = sampling(names)
        self.assertEqual(picks, sampling(names[::-1]))
        self.assertEqual(len({n.rsplit("-", 1)[0] for n in picks}), 40)
        for s in SPLITS:
            self.assertEqual(
                sorted(
                    (int(n.split("-")[-1]) - 1) // 2
                    for n in picks
                    if n.startswith(s + "-")
                ),
                list(range(10)),
            )
        res = compare({name: (0, 1) for name in picks})
        self.assertEqual(
            [res[k] for k in ("wins", "delta", "lower", "upper")], [40, 1, 1, 1]
        )

    def test_loss_stages(self):
        def stage(group, opts, pick, bits="1"):
            raw = list(
                losses(
                    "test",
                    {
                        "u1": [(0, 9, "green bike"), (10, 14, "blue")],
                        "u2": [(0, 9, "green bike")],
                    },
                    group,
                    ["green bike"],
                    bits,
                    [opts],
                    [pick],
                )
            )
            return raw[0]["stage"]

        one = [[["u1"]]]
        a = [1, 0]
        b = [1, 1]
        self.assertEqual(stage(one, [a], [a], "0"), "unpaired")
        self.assertEqual(stage([], [], []), "group_count")
        self.assertEqual(stage([[["u3"]]], [], []), "no_span")
        self.assertEqual(stage([[["u1", "u2"]]], [a], [a]), "multiple")
        self.assertEqual(stage(one, [], []), "other_turn")
        self.assertEqual(stage(one, [b], []), "other_span")
        self.assertEqual(stage(one, [a], []), "abstained")
        self.assertEqual(stage(one, [a, [2, 0]], [[2, 0]]), "misselected")
        self.assertEqual(stage(one, [a], [a]), "supported")

    def test_parent(self):
        bank = {
            1: [(0, 4, "blue"), (6, 10, "bike")],
            2: [(0, 9, "blue bike")],
            3: [(0, 4, "blue")],
        }
        result = search("blue bike", *prepare(bank, ["blue bike"]), {1: 1})
        self.assertEqual(result["span"], [[2, 0]])
        self.assertEqual(result["two"], [[2, 0]])
        self.assertEqual(result["one"], [[1, 1], [2, 0]])
        self.assertTrue(
            all(
                not x
                for x in search("blue bike", *prepare({}, ["blue bike"]), {}).values()
            )
        )

    def test_local_cache(self):
        with TemporaryDirectory() as folder:
            p = Path(folder)
            with self.assertRaises(ValueError):
                Evaluator(None, None, p).invoke("no request expected")
            with self.assertRaises(AssertionError):
                invoke(None, None, p, digest("x"), body("system", {}))
            self.assertIn("json_schema", payload("grade"))
            self.assertIn("grammar", payload([{"role": "user", "content": "pair"}]))
            self.assertNotIn("grammar", body("system", {}))
            self.assertEqual(body("system", {}, [])["grammar"], 'root ::= ("X")')
