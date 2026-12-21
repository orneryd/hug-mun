import itertools
import unittest
from collections import Counter
from types import SimpleNamespace

from grade_topics import cuts, recuts
from reallocate import pack, priorities, reallocate, restrict
from topics import DEPTH, END, first_each, ingest, queues


class TopicTest(unittest.TestCase):
    def test_same_group(self):
        r = SimpleNamespace(
            keys=["u", "x", "v"],
            replies=["a", None, "b"],
            episode={"u": 1, "x": 1, "v": 2},
            links={"challenges": [("u", "x", "z")]},
        )
        a = ingest(r, [["u", "v"], ["u", "u"]])
        self.assertEqual(a["groups"], {"u": 1, "a": 1, "x": 1, "v": 2, "b": 2})
        self.assertEqual(a["paths"], {"u": ["v"], "v": ["u"]})
        self.assertEqual(a["challenges"], {"u": ["x"], "x": ["u"]})
        with self.assertRaises(AssertionError):
            ingest(r, [["x", "foreign"]])

    def test_seen_stable(self):
        q = list("abcdef")
        groups = dict(zip(q, [0, 0, 1, 1, 2, 0], strict=True))
        self.assertEqual(first_each(q, groups, {"a"}), list("cebdf"))
        for mask in itertools.product((True, False), repeat=len(q)):
            seen = {k for k, b in zip(q, mask, strict=True) if b}
            order = first_each(q, groups, seen)
            self.assertCountEqual(order, set(q) - seen)
            missing = set(groups.values()) - {groups[k] for k in seen}
            self.assertEqual({groups[k] for k in order[: len(missing)]}, missing)

    def test_links_are_one_step(self):
        rank = dict(enumerate([1, 6, 8, 9, 10]))
        a = {
            "groups": dict(enumerate(range(5))),
            "paths": {3: [0], 4: [3]},
            "challenges": {2: [0]},
        }
        counts = Counter()
        q = queues(
            rank, dict.fromkeys(rank, 1), a, set(), dict(enumerate(range(5))), counts
        )
        self.assertEqual(q["graph"], [0, 2, 3, 1, 4])
        self.assertEqual(counts, {"path_gain": 1, "challenge_gain": 1})

    def test_whole_records(self):
        self.assertEqual(
            restrict([["a", "b"], ["c"]], {"a": 3, "b": 6, "c": 1}, 5), [["a"]]
        )
        self.assertEqual(pack("abc", {"a": 3, "b": 6, "c": 1}, [2, 3]), [["c"], ["a"]])

    def test_replies_keep_page_boundary(self):
        pages = [["a", "u"], ["b"]]
        fees = {"a": 2, "u": 4, "b": 3, "c": 1}
        orders = {"size": ["b", "c", "a"]}
        rows = list(reallocate(pages, fees, orders, sum(fees.values())))
        self.assertEqual(
            rows[-1],
            (
                100,
                [["u"], []],
                [2, 3],
                {"wide": [["a"], ["b"]], "size": [["c"], ["b"]]},
            ),
        )
        packed = {str(r): choices["size"] for r, _, _, choices in rows}
        self.assertEqual(
            list(recuts(pages, packed, fees, 10, orders["size"]))[-1],
            (100, {"u", "c", "b"}, 8),
        )
        for bad in ([["b"], []], [["c"], ["c"]], [["u"], []]):
            packed["100"] = bad
            with self.assertRaises(AssertionError):
                list(recuts(pages, packed, fees, 10, orders["size"]))

    def test_complete_unchanged(self):
        rows = list(reallocate([["u", "a"]], {"u": 5, "a": 5}, {"size": ["a"]}, 10))
        self.assertEqual(rows[-1][-1]["size"], [["a"]])
        self.assertEqual(rows[2][-1]["size"], [[]])

    def test_word_score(self):
        r = priorities(
            {"a": 1, "b": 2},
            {"a": 9, "b": 9},
            {"a": set(), "b": {"dog"}},
            {"dog"},
            {"a": 1, "b": 2},
        )
        self.assertEqual(r["root"], ["a", "b"])
        self.assertEqual(r["match"], ["b", "a"])

    def test_duplicate_and_oversize(self):
        for k in ("a", "b"):
            with self.assertRaises(AssertionError):
                list(
                    cuts(
                        {"opened": ["a"], "bytes": 1},
                        [[k]] + [[]] * (END - DEPTH - 1),
                        {"a": 1, "b": 32001},
                        32002,
                    )
                )
