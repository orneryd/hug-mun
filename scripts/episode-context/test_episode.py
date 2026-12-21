import unittest
from itertools import product
from types import SimpleNamespace

from clock_trial import reorder, select
from echoes import stress, unique
from episode_audit import windows
from episodes import context, priority


class Episodes(unittest.TestCase):
    def test_joins_only_index_neighbors(self):
        bank = {
            "u1": [(0, 4, "bike"), (6, 10, "left"), (12, 15, "now")],
            "u2": [(0, 5, "Marta")],
        }
        w = windows(bank, bank)
        self.assertEqual(
            [r[2] for r in w["u1"]], ["bike", "left", "now", "bike left", "left now"]
        )
        self.assertEqual(w["u2"], bank["u2"])
        self.assertEqual(len(windows(bank, {"u1": bank["u1"][::2]})["u1"]), 2)
        self.assertEqual(
            len(windows(bank, {"u1": [(0, 2, "bi"), bank["u1"][1]]})["u1"]), 2
        )

    def test_sparse_time_cue(self):
        m = {
            ("u1", 0): SimpleNamespace(
                text="Mara arrived", terms={"mara"}, kinds={"action"}
            ),
            ("u1", 1): SimpleNamespace(text="Then at 3", terms={"3"}, kinds={"time"}),
        }
        self.assertEqual(
            context({"u1": [1, 2]}, m.get, [("u1", 0)], set(), set()), [("u1", 1)]
        )

    def test_stable_origin(self):
        for n in range(7):
            for seq in product(range(3), repeat=n):
                items = list(range(n))
                origins = dict(enumerate(seq))
                self.assertEqual(
                    unique(items, origins), [seq.index(o) for o in dict.fromkeys(seq)]
                )
        self.assertEqual(unique(["a", "b", "c"], {"a": 1, "b": 2, "c": 1}), ["a", "b"])

    def test_stress(self):
        result = stress(list(range(10)), dict.fromkeys(range(10), 0.25))
        self.assertEqual(result["one"], result["clean"])
        self.assertEqual(result["copies"], result["clean"])
        self.assertEqual(len(set(result["echo"])), 5)

    def test_targeted(self):
        for is_anchor in (False, True):
            v = SimpleNamespace(age=1, anchor=is_anchor)
            self.assertEqual(
                priority(v, "targeted", [1, 0.25]), 1 if is_anchor else 0.25
            )
            self.assertEqual(priority(v, "globalAge", [1, 0.25]), 0.25)
        self.assertEqual(
            reorder(["old", "new"], lambda k: 0.25 if k == "old" else 1), ["new", "old"]
        )

    def test_pair_is_atomic(self):
        r = {"links": [[["u1", 0], ["u3", 2]], [["u5", 1], ["u7", 2]]], "Pair": [0, 1]}
        self.assertEqual(
            select(r, "Pair", lambda k: 0.25 if k[0] == "u1" else 1), r["links"][1]
        )
        self.assertEqual(select({**r, "Pair": []}, "Pair", lambda k: 1), [])
