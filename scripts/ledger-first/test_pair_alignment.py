"""Boundary checks using invented data only."""

import unittest
from itertools import product

from line_evidence import render
from pair_alignment import Trace, request, run
from pair_alignment_placebo import swap
from pair_alignment_reports import conclusions
from pair_alignment_score import controls, decode, fate, replay


class PairTest(unittest.TestCase):
    def test_swap(self):
        views = {
            f"case-{i}-5": {
                "draft": ["thing", "plain"],
                "context": [*render(["thing"], hint), "plain"],
            }
            for i, hint in enumerate(["cat", "dog", "basket", "kitten"])
        }
        result, stats = swap(views)
        self.assertEqual(len(stats), 4)
        self.assertTrue(
            all(
                x["length"] == x["replacement"] and x["name"] != x["donor"]
                for x in stats
            )
        )
        self.assertEqual(result["case-0-5"]["placebo"], views["case-1-5"]["context"])
        with self.assertRaises(ValueError):
            swap({"A-1": views["case-0-5"], "A-2": views["case-1-5"]})
        with self.assertRaises(ValueError):
            swap({"A-1": views["case-0-5"], "B-1": views["case-0-5"]})

    def test_competition(self):
        self.assertEqual(fate([2, 1], 1, 2, "YES"), "both")
        self.assertEqual(fate([1, 2], 1, 1, "YES"), "event")
        self.assertEqual(fate([2, 1], 1, 3, "YES"), "line")
        self.assertEqual(fate([2, 1], 1, 1, "YES"), "kept")
        self.assertEqual(fate([2, 3], 1, 1, "NO"), "no")
        with self.assertRaises(AssertionError):
            fate([2, 3], 1, 1, "YES")

    def test_order(self):
        self.assertEqual(decode(3, 4, "b01101"), [2, 1, 0, 3])
        self.assertEqual(decode(2, 4, "b11"), [1, 2, 0, 0])
        self.assertEqual(decode(1, 2, "b00"), [0, 0])
        for bad in ("b11", "b", "b0a", "y1"):
            with self.assertRaises(AssertionError):
                decode(1, 1, bad)

    def test_all_paths(self):
        for bits in product("01", repeat=9):
            pool = [1, 2, 3]
            used = 0
            picks = []
            for _ in range(3):
                picked = 0
                for k in pool:
                    used += 1
                    if bits[used - 1] == "1":
                        picked = k
                        break
                if picked:
                    pool.remove(picked)
                picks.append(picked)
            self.assertEqual(decode(3, 3, "b" + "".join(bits[:used])), picks)

    def test_coupling(self):
        pairs = {(("A", 1), ("B", 2)), (("B", 2), ("A", 3))}
        result = {(m, k): v for m, k, v in conclusions(pairs)}
        self.assertEqual(result["joint", "same"], {0})
        self.assertEqual(result["joint", "order"], {-1})
        self.assertEqual(result["independent", "same"], {0, 1})
        self.assertEqual(result["independent", "order"], {0, -1})
        self.assertTrue(all(not v for _, _, v in conclusions(set())))

    def test_conflict(self):
        pairs = {(("A", 4), ("A", 5)), (("A", 6), ("B", 4))}
        self.assertEqual(
            [v for m, k, v in conclusions(pairs) if m == "joint"], [{0, 1}, {1, -1}]
        )

    def test_prompts(self):
        self.assertEqual(request([{"content": "a" * 16000}])["temperature"], 0)
        with self.assertRaises(AssertionError):
            request([{"content": "a" * 16001}])

        def equiv(first_paragraph, second_paragraph, llm):
            result = llm.invoke([{"content": first_paragraph + " " + second_paragraph}])
            return result.content == "YES"

        env = {"llm_equivalence": equiv}
        group = ("x", {"rubric": ["a", "b"]}, [])
        lines = ["b", "z"]

        def equal(p, k):
            a, b = p["messages"][0]["content"].split()
            return "YES" if a == b else "NO"

        j = Trace(equal)
        self.assertEqual(run(env, "other", group, lines, j), [0, 1])
        r = {k: str(x) for k, x in j.summary("x", "other").items()}
        self.assertEqual(r["bits"], "b001")
        seen = {}
        self.assertEqual(replay(env, group, lines, r, seen), [0, 1])
        with self.assertRaises(AssertionError):
            replay(env, group, lines, r | {"bits": "b000"}, seen)
        with self.assertRaises(AssertionError):
            replay(env, group, ["b", "y"], r, {})
        with self.assertRaises(AssertionError):
            replay(env, group, lines, r | {"bits": "b0010"}, {})
        self.assertEqual(
            [r["any_yes"] for r in controls([("x", 9, [0, 1, 2, 3, 5, 9])])],
            [1, 2, 3, 4, 5],
        )
