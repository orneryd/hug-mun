import unittest

from review import plan

from grade_routes import verify
from routes import choices, fuse, index


class Routes(unittest.TestCase):
    def test_alias_leads_only(self):
        ids = list("abcdefgh")
        groups = [{"form": "mara", "items": [{"id": k} for k in "ah"]}]
        frames = {
            k: [[0, 10, 1, 2, "repair", [], [], ["negative_cue"]]] if k in "ag" else []
            for k in ids
        }
        graph = index(ids, groups, [list("ah")], frames)
        result = choices(
            graph, ["a"], "Mara repair", dict(zip(ids, range(8), strict=True)), set(ids)
        )
        self.assertEqual(result["participant"], ["h"])
        self.assertEqual(result["activity"], ["g"])
        self.assertEqual(set(result["near"]), set("bcd"))
        self.assertEqual(result["semantic"], ["g", "h"])
        self.assertEqual(set(result["union"]), set("bcdgh"))
        self.assertEqual(result["ordinary"], [])
        with self.assertRaises(AssertionError):
            index(ids, groups, [list("ha")], frames)

    def test_merged_queues(self):
        graph = {
            "a": [
                ("activity", {"repair"}, ["a", "c", "e"]),
                ("participant", {"mara"}, ["a", "b"]),
            ],
            "d": [("activity", {"repair"}, ["d", "e"])],
        }
        ids = list("abcde")
        result = choices(
            graph,
            ["a", "d"],
            "repair",
            dict(zip(ids, range(5), strict=True)),
            set("bce"),
        )
        self.assertEqual(result["semantic"], list("ceb"))
        self.assertEqual(result["activity"], list("ce"))
        self.assertEqual(result["near"], [])

    def test_high_frequency_excluded(self):
        ids = list(range(65))
        graph = index(ids, [], [], {k: [[0, 1, 0, 1, "swim"]] for k in ids})
        self.assertEqual(
            choices(graph, [0], "swim", {k: k for k in ids}, set(ids))["activity"], []
        )

    def test_preserves_tail(self):
        baseline = list(range(120))
        self.assertEqual(fuse(baseline, []), baseline)
        self.assertEqual(fuse(baseline, [119]), [119] + baseline[:-1])
        self.assertEqual(sorted(fuse(baseline, list(reversed(baseline)))), baseline)
        with self.assertRaises(AssertionError):
            fuse(baseline, [120])

    def test_new_dispute(self):
        groups = {"a": ("a", "b"), "b": ("a", "b")}
        fees = {"a": 10, "b": 300}
        page = plan(
            ({}, set(), set(), [], {}),
            {"a": 0, "b": 1},
            {},
            groups,
            fees,
            {},
            "guided",
            limit=100,
            promote=["a"],
        )
        self.assertEqual(verify(page, {}, groups, fees, set(), 100), ({"a"}, {"b"}))
        page["header"][0] = "unverified"
        with self.assertRaises(AssertionError):
            verify(page, {}, groups, fees, set(), 100)


class Prices(unittest.TestCase):
    def test_density_and_depth(self):
        from cost import rankings

        users = list(range(100))
        rows = {u: [u, u + 100] for u in users}
        fees = {i: 100 for i in range(200)}
        fees[100] = 1
        result = {
            a: (path, order)
            for a, path, order in rankings(users, rows, fees, users[::-1])
        }
        for _, order in result.values():
            self.assertEqual(sorted(order), list(range(200)))
        self.assertEqual(result["ordinary"][1][:2], [0, 100])
        self.assertEqual(result["priced"][1][0], 100)
        self.assertEqual(len(result["priced96"][0]), 96)
        self.assertEqual(len(result["priced_all"][0]), 100)
        self.assertEqual(
            result["semantic"][1],
            [k for u in fuse(users, users[::-1]) for k in rows[u]],
        )

    def test_capacity_requires_disputes(self):
        from cursor import wire

        from ceiling import price

        graph = {"a": ("a", "b"), "b": ("a", "b")}
        fees = {"a": 2, "b": 3, "c": 4}
        self.assertEqual(
            price({"c"}, set(), {"c": "a"}, graph, fees),
            9 + len(wire(["disputed", [], [], []])),
        )
        self.assertEqual(
            price({"c"}, {"a", "b"}, {"c": "a"}, graph, fees),
            4 + len(wire(["disputed", [], [], []])),
        )


class ComponentTests(unittest.TestCase):
    def test_parent_indirect_and_budget(self):
        from reserve_routes import allocate

        group = {"a": ("a", "b"), "b": ("a", "b")}
        parents = {"r": "a"}
        fees = {"r": 120, "a": 90, "b": 90, "x": 100}
        for share in (0, 2, 4):
            small = allocate(
                ["r", "x", "a", "b"], fees, group, parents, set(), 210, share, parents
            )
            self.assertEqual(small["more"], ["x"])
            self.assertGreater(small["deferred"], 0)
            large = allocate(
                ["r", "x", "a", "b"], fees, group, parents, set(), 500, share, parents
            )
            self.assertEqual(set(large["more"]), set(fees))
            self.assertEqual(large["deferred"], 0)
            self.assertFalse(verify(large, parents, group, fees, set(), 500)[1])

    def test_indivisible_subset(self):
        from reserve_routes import allocate

        fees = {"x": 11, "y": 11, "z": 11}
        ordinary = allocate(
            ["x", "y", "z"], fees, {}, {}, set(), 22, 0, {"z"}, header=False
        )
        half = allocate(
            ["x", "y", "z"], fees, {}, {}, set(), 22, 2, {"z"}, header=False
        )
        self.assertEqual(ordinary["more"], ["x", "y"])
        self.assertEqual(half["more"], ["x", "z"])
        self.assertEqual(half["cost"], 22)
