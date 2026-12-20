from unittest import TestCase

from followups import separate
from review import mapping
from sensitivity import resolve, separate_one
from union_paths import combine, related


class Distinctions(TestCase):
    def test_different_targets_same_observation(self):
        self.assertEqual(separate({"minute": [8, 8]}, ["x", "y"]), [])
        self.assertEqual(separate({}, ["x", "x"]), [()])
        self.assertEqual(
            separate({"time": [1, 2, 3], "tag": [8, 8, 9]}, ["x", "x", "y"]),
            [("tag",), ("time",)],
        )

    def test_fields_needed_jointly(self):
        fields = {"a": [0, 1, 0, 1], "b": [0, 0, 1, 1], "constant": [0] * 4}
        self.assertEqual(separate(fields, list("ABCD")), [("a", "b")])

    def test_reply_can_be_uniquely_wrong(self):
        table = {"x": {"left": 1, "right": 2}, "y": {"left": 3, "right": 4}}
        self.assertEqual(resolve(table, {"left": 3}), ["y"])
        self.assertEqual(resolve(table, {"left": 3, "right": 2}), [])
        self.assertEqual(resolve(table, {"left": 3, "right": 4}), ["y"])

    def test_require_same_minute_and_all_other_tracks(self):
        a = {0: ("a", 5, 0), 1: ("b", 6, 0)}
        b = a | {0: ("b", 5, 0)}
        self.assertEqual(separate_one([a, b], 0), [("a", "b", 0, 1)])
        self.assertEqual(separate_one([a, b | {1: ("a", 6, 0)}], 0), [])
        self.assertEqual(separate_one([a, b | {0: ("b", 4, 0)}], 0), [])

    def test_rotation_maintains_choice_set(self):
        case = {"options": ["r01", "r02", "r03"], "subject": "r02"}
        direct = mapping(case, None)
        letters = [mapping(case, n) for n in range(3)]
        for group in letters:
            self.assertEqual(set(group.values()), set(direct))
            self.assertEqual(group["A"], "ASK r01")
            self.assertEqual(group["C"], "ASK r03")
        self.assertEqual({g["B"] for g in letters}, {"HOLD", "CHECK", "ASK r02"})

    def test_year_conflict_demotes_related_topics(self):
        bank = {"u1": [(0, 0, "Market bicycle 2024"), (0, 0, "Market bicycle 2025")]}
        pair = (("u1", 0), ("u1", 1))
        self.assertFalse(related(bank, {}, set(), pair))
        bank["u1"][1] = (0, 0, "Market bicycle")
        self.assertTrue(related(bank, {"u1": [[], []]}, set(), pair))

    def test_clipped_anchor_and_no_flat_fallback(self):
        bank = {"u1": [(0, 4, "Bike"), (5, 13, "Repaired")]}
        cross = {"pairs": [], "joint": [], "flat": []}
        local = {"pairs": [("u1", 0, 1)], "joint": [], "flat": [0]}
        for mode, limit in (("Pair", 4), ("flat", 3)):
            res, n = combine(
                bank, {}, [["u1", 0, 0, limit]], "bike", cross, local, mode
            )
            self.assertEqual((res["pairs"], n), ([], 0))

    def test_shared_destination_added_once(self):
        bank = {"u1": [(0, 4, "Bike"), (5, 13, "Repaired")], "u2": [(0, 4, "Bike")]}
        index = {"u1": [[], []], "u2": [[]]}
        cross = {"pairs": [(("u2", 0), ("u1", 1))], "joint": [0], "flat": []}
        local = {"pairs": [("u1", 0, 1)], "joint": [0], "flat": []}
        res, _ = combine(
            bank,
            index,
            [["u1", 0, 0, 4], ["u2", 0, 0, 4]],
            "bike",
            cross,
            local,
            "mixed",
        )
        self.assertEqual(res["pairs"], cross["pairs"])
