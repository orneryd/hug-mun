from itertools import product
from types import SimpleNamespace
from unittest import TestCase

from repeat import PREFIX

from blend import merge
from gaps import local, pack
from limits_audit import audit
from sightings import color, leads


class Chains(TestCase):
    def test_radius(self):
        self.assertEqual(local([]), [])
        self.assertEqual(local([1]), [1])
        self.assertEqual(local([1, 0, 1]), [1.2, 1.1, 1.2])
        self.assertEqual(local([1] + [0] * 7)[-1], 0)
        self.assertGreater(local([1] + [0] * 6)[-1], 0)
        self.assertEqual(local([1, 0, 0, 1]), list(reversed(local([1, 0, 0, 1]))))

    def test_fits_whole(self):
        i = SimpleNamespace(
            keys=["u1", "u3"],
            bank={"u1": [[0, 12, "event number"]], "u3": [[0, 10, "first date"]]},
        )
        terms = {0: [(0, 0)], 1: [(0, 0)]}
        pairs = [(("u1", 0), ("u3", 0))]
        for budget, expected in [(11, 1), (10, 0), (24, 2)]:
            page, cost = pack(i, terms, [0, 0], pairs, [0], len(PREFIX) + budget)
            self.assertEqual(len(page["rows"]), expected)
            self.assertEqual(cost["intact"], int(expected == 2))

    def test_frozen_sources(self):
        bank = {
            "u1": [[0, 10, "old report"]],
            "u2": [[0, 10, "old report"]],
            "u3": [[0, 10, "new report"]],
        }
        scores = {(k, 0): 1 for k in bank}
        original = [["u1", 0, 0, 3], ["u2", 0, 0, 10]]
        more = [[k, 0, 0, 10] for k in bank]
        for keep, share in product([True, False], repeat=2):
            page, cost = merge(
                bank, scores, original, original, more, more, keep, share
            )
            self.assertEqual(page["rows"], original + [more[2]])
            self.assertEqual(cost["removed"], 0)

    def test_display_vs_order(self):
        groups = [[["u1"]], [["u3"]]]
        bank = {
            "u1": [(0, 7, "bicycle"), (8, 15, "repairs")],
            "u3": [(0, 11, "green house")],
        }
        ref = ["bicycle repairs", "green house"]
        self.assertEqual(audit(groups, bank, ref)["reason"], "split_text")
        self.assertEqual(
            audit(groups, bank, list(reversed(ref)))["reason"], "discussion_order"
        )
        self.assertEqual(audit(groups[:1], bank, ref)["reason"], "too_few_turns")
        self.assertEqual(
            audit(groups, bank, ["red car", ref[1]])["reason"], "missing_words"
        )
        self.assertEqual(audit(groups, bank, [ref[1], ref[1]])["reason"], "turn_reuse")
        bank["u1"] = [(0, 15, ref[0])]
        self.assertEqual(audit(groups, bank, ref)["reason"], "complete")


class Evidence(TestCase):
    def test_literals(self):
        self.assertEqual(color("grey, gray"), "gray")
        self.assertEqual(color("Blue car"), "blue")
        for text in ("blue or green", "blueberry", "unknown"):
            self.assertEqual(color(text), "")

    def test_all_vote_subsets(self):
        paint = {k: "blue" for k in "tabc"}
        for votes in product(("x", "y", "xy"), repeat=3):
            pool = {k: list(v) for k, v in zip("abc", votes, strict=True)}

            def read(order, pool=pool):
                return leads("t", ["x", "y"], pool, order, paint)

            a, b, _ = read("abc")
            with_one_removed = [read("abc".replace(k, ""))[0] for k in "abc"]
            self.assertEqual(bool(b), bool(a) and all(r == a for r in with_one_removed))
        with self.assertRaises(ValueError):
            leads("t", ["x"], {"a": ["x"]}, ["a", "a"], paint)
        with self.assertRaises(ValueError):
            leads("t", ["x"], {"t": ["x"]}, ["t"], paint)
        with self.assertRaises(ValueError):
            leads("t", ["x"], {}, ["a"], paint)
