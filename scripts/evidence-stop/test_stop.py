"""No question labels. Construct mismatches between roles, activities and sources."""

import unittest
from types import SimpleNamespace

from report_stop import ready
from stop_pages import read
from stop_read import bind, inspect_read, requirements, trace


class StopTest(unittest.TestCase):
    def test_empty(self):
        r = inspect_read(set(), {}, {"r"})
        self.assertFalse(r["type"] or r["anchored"] or r["supported"])

    def test_split_role(self):
        need = requirements({"units": ["when"], "temporal": ["completed"]})
        marks = {
            "date": bind(need, "when", {"scheduled"}, True, False),
            "act": bind(need, "money", {"completed"}, True, False),
        }
        s = inspect_read(need, marks, set(marks))
        self.assertTrue(s["type"])
        self.assertFalse(s["anchored"])
        self.assertEqual(set(s["missing"]), need)

    def test_unseen(self):
        need = {"unit/when"}
        marks = {"r": bind(need, "when", set(), True, False)}
        self.assertFalse(inspect_read(need, marks, {"other"})["anchored"])
        self.assertTrue(inspect_read(need, marks, {"r"})["anchored"])
        marks["later"] = bind(need, "when", set(), True, True)
        self.assertFalse(inspect_read(need, marks, {"r", "later"})["anchored"])
        self.assertTrue(inspect_read(need, marks, {"r", "later"})["flagged"])

    def test_specific(self):
        need = requirements({"units": ["money", "amount"], "temporal": []})
        self.assertEqual(need, {"unit/money"})
        marks = {"r": bind(need, "money", set(), False, False)}
        self.assertFalse(inspect_read(need, marks, {"r"})["anchored"])

    def test_traversal(self):
        reader = SimpleNamespace(
            keys=["A", "B", "C"], replies=[None] * 3, challenges={}
        )
        g = SimpleNamespace(r=reader, joins={0: [(0, 2)]})
        need = {"unit/money"}
        marks = {
            "A": bind(need, "money", set(), False, False),
            "C": bind(need, "money", set(), True, False),
        }
        first = {"opened": ["A"], "bytes": 5, "spans": [], "preview": 0}
        costs = {"A": 5, "B": 23000, "C": 22000}
        base = trace(g, [0, 1, 2], first, costs, need, marks, False)
        guided = trace(g, [0, 1, 2], first, costs, need, marks, True)
        self.assertEqual(base[0]["more"], ["B"])
        self.assertEqual(guided[0]["more"], ["C"])
        row = {"ordinary": base, "guided": guided, "first": first, "decision": None}
        self.assertEqual(read(row, "type")[1], 0)
        self.assertEqual(read(row, "anchored")[1], 2)
        self.assertEqual(read(row, "guided_stop")[1], 1)
        self.assertEqual(read(row, "guided_stop")[0]["bytes"], 22005)
        self.assertEqual(first["opened"], ["A"])

    def test_reports(self):
        links = {"a": [[1], [], []], "b": [[], [-1], []], "c": [[], [], [-1, 1]]}
        self.assertTrue(ready(links, {"a"}, "conditional"))
        self.assertFalse(ready(links, {"a", "b"}, "all"))
        self.assertTrue(ready(links, set(links), "all"))

    def test_ordered_fill(self):
        import itertools

        from horizon import fill

        for costs in itertools.product((1, 2, 3, 7), repeat=5):
            prices = dict(enumerate(costs))
            for pre in (set(), {0, 3}):
                got = fill(list(prices), prices, pre, 3, 4)
                expected = []
                seen = pre.copy()
                for _ in range(3):
                    left = 4
                    page = []
                    for k, p in prices.items():
                        if k not in seen and p <= left:
                            left -= p
                            page.append(k)
                            seen.add(k)
                    expected.append(page)
                self.assertEqual(got, expected)

    def test_prefix(self):
        from prefix_limits import limits

        self.assertEqual(
            list(limits(["a", "b", "c"], {"a": 11, "b": 22, "c": 2}, 100)),
            [(10, set(), 0), (25, {"a"}, 11), (50, {"a", "b", "c"}, 35)],
        )
        self.assertEqual(next(iter(limits(["a"], {"a": 10}, 100))), (10, {"a"}, 10))
