from unittest import TestCase

from repeat import lengths, unpack

from neighbors import pack, proposals
from rejoin import TimelineConflict, agreements, compare, splice
from score_joint import pooled


class Replacement(TestCase):
    def test_no_vacuous_agreement(self):
        with self.assertRaisesRegex(TimelineConflict, "NO_FEASIBLE_HISTORY"):
            agreements([])
        self.assertEqual(compare([{0: ("a",)}], [], 0)["status"], "NO_FEASIBLE_HISTORY")

    def test_hidden_alternative(self):
        old = [{0: ("a",), 1: ("b",), 2: ("b",)}]
        new = [{0: ("a",), 1: ("a",), 2: ("b",)}]
        result = compare(old, new, 0)
        self.assertEqual(
            (result["false_conflict"], result["remote"], result["missed"]), (1, 1, 1)
        )
        result = compare(old, old + new, 0)
        self.assertEqual((result["false_conflict"], result["spurious"]), (0, 1))

    def test_rejoin_boundary_and_mismatch(self):
        rest = [{5: ("v", 5, 0)}]
        opts = [("v", 6, 0), ("v", 7, 0), ("w", 7, 1), ("w", 6, 0)]
        result = list(
            splice(rest, 2, opts, "a", {5: {"place": "b"}}, {("a", "b"): 2}, {(2, 2)})
        )
        self.assertEqual([x[2] for x in result], [opts[1], opts[3]])
        self.assertEqual(rest, [{5: ("v", 5, 0)}])


class Context(TestCase):
    def test_clipped_and_missing_are_atomic(self):
        bank = {"u1": [(0, 5, "alpha"), (6, 10, "beta")]}
        rows = [["u1", 0, 1, 4]]
        rec = {"pairs": [("u1", 0, 1)], "joint": [0], "flat": []}
        exact = min(lengths(bank, [["u1", 0, 0, 5], ["u1", 1, 0, 4]])[::2])
        for mode, limit in (("Pair", exact - 1), ("missing", exact), ("flat", exact)):
            self.assertEqual(pack(bank, rows, rec, mode, limit)[0]["rows"], rows)
        page, stats = pack(bank, rows, rec, "Pair", exact)
        self.assertEqual(
            (stats["added"], stats["restored"], stats["chars"]), (1, 1, exact)
        )
        self.assertEqual([r[2] for r in unpack(bank, page)[2]["u1"]], ["alpha", "beta"])

    def test_no_duplicate_charge_for_shared_end(self):
        text = "repeated " * 14
        bank = {"u1": [(i * 150, i * 150 + len(text), text) for i in range(4)]}
        rows = [["u1", i, 0, len(text)] for i in (0, 2, 3)]
        pairs = proposals(bank, rows, "when?", {"u1": 1}, {})
        self.assertEqual(set(pairs), {("u1", 0, 1), ("u1", 1, 2)})
        page, stats = pack(bank, rows, {"pairs": pairs, "joint": [0, 1]}, "Pair")
        self.assertEqual(
            (page["mode"], stats["added"], stats["used"]), ("repeat", 1, 1)
        )
        self.assertEqual(stats["chars"], lengths(bank, rows)[0] + 6)

    def test_do_not_bridge_unseen_statement(self):
        raw = {"u1": {0: {"a"}, 2: {"b"}}, "u2": {1: {"c"}}}
        self.assertEqual(pooled(raw, 1), pooled(raw, 0))
        self.assertEqual(pooled(raw, 2)["u1"][-1], {"a", "b"})


class Explanations(TestCase):
    def test_two_contradictions_survive_different_deletions(self):
        from explain import minimize

        def ok(keys):
            return not ({1, 2} <= keys or {1, 3, 4} <= keys)

        all_ids = frozenset((1, 2, 3, 4, 5))
        a = minimize(ok, all_ids, sorted(all_ids))
        b = minimize(ok, all_ids, sorted(all_ids, reverse=True))
        self.assertEqual(a, {1, 3, 4})
        self.assertEqual(b, {1, 2})
        self.assertFalse(ok(all_ids - {2}))
        self.assertTrue(ok(all_ids - {1}))

    def test_feasible_inputs_cannot_explain_a_conflict(self):
        from explain import minimize

        with self.assertRaises(AssertionError):
            minimize(lambda _: True, frozenset((1,)), (1,))

    def test_multi_report_conflict_needs_all_peers(self):
        from explain import explain

        base = [("v1", "A", "home", 0, 0), ("v2", "B", "home", 0, 0)]
        places = ("one", "two", "three")
        items = {
            i: {"place": p, "lo": 5, "hi": 5, "received": 6, "pattern": "?", "id": p}
            for i, p in enumerate(places)
        }
        roads = {(p, q): 1 for p in places for q in (*places, "home")}
        result = explain(items, base, roads, 6, 2)
        self.assertEqual(
            (result["size"], result["multiple"], result["one_peer"]), (3, 0, 0)
        )
        self.assertEqual(result["repairable_by_peer"], 2)
