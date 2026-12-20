"""Source links, report order, reservation and ambiguity boundaries."""

import unittest

from report_dates import choose
from report_losses import group_count
from span_graph import walk
from span_read import LIMIT, ranked, select, take
from span_score import ordering


class ReportSpans(unittest.TestCase):
    def test_unordered_graph(self):
        self.assertEqual(walk([9, 5, 1], [(5, 9), (1, 5)]), [1, 5, 9])
        self.assertEqual(walk([4], []), [4])
        for edges in ([(1, 5)], [(1, 5), (5, 1)], [(1, 5), (1, 9)], [(1, 5), (5, 8)]):
            with self.assertRaises(ValueError):
                walk([1, 5, 9], edges)

    def test_nested_citations(self):
        evidence = {"u1": [[0, 4, "bike"]], "u5": [[0, 3, "car"]]}
        groups = [[["u1", "u2"], ["u5"]], [["u1"]], [["u1"]], [[]]]
        r = ordering(groups, ["car", "bike", "road", "vehicle"], evidence)
        self.assertEqual(
            [
                r[k]
                for k in (
                    "hit",
                    "complete",
                    "lexical",
                    "ordered",
                    "reversed",
                    "tied",
                    "pairs",
                )
            ],
            [3, 0, 2, 0, 2, 1, 6],
        )
        r = ordering([[["u1", "u7"]]], ["bike"], evidence)
        self.assertEqual((r["hit"], r["lexical"]), (0, 0))
        self.assertEqual(ordering([[["u1"]]], [], evidence)["aligned"], 0)

    def test_reserve(self):
        bank = {
            "u1": [[0, 5, "Bike."], [6, 21, "March 11, 2025."]],
            "u2": [[0, 15964, "x" * 15964]],
        }
        keys = ["u2", "u1"]
        order, _ = ranked(bank, keys, "bike")
        _, without = take(bank, keys, order)
        self.assertNotIn(1, without["u1"])
        text, pointers = take(bank, keys, order, reserved=[("u1", 1)])
        self.assertEqual(pointers, {"u1": [0, 1]})
        self.assertEqual(text.count("March"), 1)
        self.assertLessEqual(len(text), LIMIT)
        with self.assertRaises(AssertionError):
            take(bank, keys, order, reserved=[("u1", 1), ("u1", 1)])

    def test_one_opportunity_per_source(self):
        bank = {"u1": [[0, 4, "bike"], [5, 8, "car"]], "u5": [[0, 5, "truck"]]}
        orders, _ = ranked(bank, ["u5", "u1"], "car")
        self.assertEqual(orders["u1"], [1, 0])
        body, ids = take(bank, ["u5", "u1"], orders)
        self.assertEqual(ids, {"u1": [0, 1], "u5": [0]})
        self.assertEqual(body, "[u1@0:4] bike\n[u1@5:8] car\n[u5@0:5] truck\n")

    def test_no_date_transfer(self):
        docs = {"u1": (1, "", "Bike. March 11, 2025.", "")}
        bank = {
            "u1": [
                [0, 5, "Bike.", "O", False, []],
                [6, 21, "March 11, 2025.", "O", False, [[2025, 3, 11]]],
            ]
        }
        arms = list(select(bank, docs, "bike", ["u1"], ["u1"]))
        self.assertEqual(len(arms), 6)
        self.assertTrue(all(v == {"u1": [0, 1]} for _, _, v in arms))
        self.assertEqual(bank["u1"][0][5], [])
        self.assertEqual(bank["u1"][1][5], [[2025, 3, 11]])

    def test_mapped_and_repeated(self):
        groups = [[["u1", "u2"]], [["u3"], ["u2"]], [[]]]
        self.assertEqual(group_count(groups, {"u1"}), 0)
        self.assertEqual(group_count(groups, {"u2"}), 1)
        self.assertEqual(group_count(groups, {"u1", "u2"}), 2)

    def test_day_chain(self):
        bank = [
            {"role": "O", "dates": [[2025, 1, d]], "blocked": False} for d in (3, 1)
        ]
        edges = {1: ("test", 2, 1), 2: ("test", 3, 1)}
        graph = ({("test", 0): 1, ("test", 1): 2}, {1: 3, 2: 1}, edges)
        _, r = choose(bank, ["return", "leave"], [0, 1], "test", graph)
        self.assertEqual((r["calendar"], r["strict"]), ("2", "2"))
        bank[0]["blocked"] = True
        _, r = choose(bank, ["return", "leave"], [0, 1], "test", graph)
        self.assertEqual((r["calendar"], r["strict"]), ("2", "U"))
        edges[1] = ("different", 2, 1)
        with self.assertRaises(ValueError):
            choose(bank, ["return", "leave"], [0, 1], "test", graph)

    def test_refuse_reuse(self):
        bank = [{"role": "O", "dates": [[2025, 2, 2]], "blocked": False}]
        _, r = choose(bank, ["arrive", "leave"], [0, 0], "a", ({}, {}, {}))
        self.assertEqual((r["strict"], r["calendar"]), ("U", "U"))
