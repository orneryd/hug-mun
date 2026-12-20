from itertools import combinations
from unittest import TestCase

from action_bank import mentions
from bridge import Index
from repeat import lengths, unpack

from check_history import peers
from discussions import candidates, neighbor
from pages import add
from partitions import group
from withdrawals import invalidated, minimal


class Histories(TestCase):
    def test_same_options_do_not_prove_identity(self):
        worlds = [{0: ("A",), 1: ("A",), 2: ("B",)}, {0: ("B",), 1: ("B",), 2: ("A",)}]
        ids = {0: "a", 1: "b", 2: "c"}
        n, groups = group(worlds, ids)
        self.assertEqual(n, 2)
        self.assertEqual({x["names"] for x in groups}, {"A B"})
        self.assertEqual(peers({x["id"]: x["group"] for x in groups}), {("a", "b")})
        self.assertEqual(group(reversed(worlds), ids), (n, groups))
        worlds.append({0: ("A",), 1: ("B",), 2: ("B",)})
        self.assertEqual(len({x["group"] for x in group(worlds, ids)[1]}), 3)
        self.assertEqual(group(worlds[:2], ids), (n, groups))

    def test_no_empty_or_mixed_snapshots(self):
        with self.assertRaises(ValueError):
            group([], {})
        with self.assertRaises(ValueError):
            group([{0: ("A",)}, {1: ("B",)}], {0: "a", 1: "b"})

    def test_two_causes_must_be_joint(self):
        table = {
            ("A", "B"): minimal({frozenset(x) for x in ("x", "xy", "xz", "yz", "xyz")})
        }
        allowed = set("xyz")
        self.assertEqual(table[("A", "B")], {frozenset("x"), frozenset("yz")})
        for size in range(3):
            for c in combinations(allowed, size):
                expected = "x" in c or {"y", "z"}.issubset(c)
                self.assertEqual(bool(invalidated(table, set(c), allowed)), expected)
        for c in ({"q"}, allowed):
            with self.assertRaises(ValueError):
                invalidated(table, c, allowed)


class Sections(TestCase):
    def setUp(self):
        self.bank = {
            k: [[0, len(t), t, None, False, []]]
            for k, t in (
                ("u1", "Mara booked repairs"),
                ("u2", "Mara paid for repairs"),
                ("u3", "Mara scheduled repairs"),
            )
        }
        self.index = Index(
            self.bank, {k: [mentions(v[0][2])] for k, v in self.bank.items()}
        )
        self.rows = [["u1", 0, 0, len(self.bank["u1"][0][2])]]
        self.heads = {"u1": "u1", "u2": "u1", "u3": "u3"}
        self.stamps = {"u1": (1, 0), "u3": (3, 0)}

    def choices(self):
        return candidates(
            self.index,
            self.rows,
            "repairs",
            dict.fromkeys(self.bank, 1),
            self.heads,
            self.stamps,
        )

    def test_boundary(self):
        offers = self.choices()
        self.assertEqual(offers["group"], [(("u1", 0), ("u2", 0))])
        self.assertEqual(len(offers["open"]), 2)
        self.rows[0][-1] -= 1
        self.assertEqual(self.choices(), {"group": [], "open": []})
        self.assertIsNone(neighbor([(1, "u1", 0, 1)], 1))

    def test_exact_cost(self):
        bounds = lengths(self.bank, self.rows)
        offer = {"pairs": self.choices()["group"], "flat": [0], "joint": []}
        size = bounds[2] + len(self.bank["u2"][0][2]) + 1
        for flat, limit, gain in [
            (True, size, 1),
            (True, size - 1, 0),
            (False, size, 0),
        ]:
            page, stats = add(self.bank, self.rows, offer, flat, bounds, limit)
            self.assertEqual(stats["used"], gain)
            self.assertEqual(unpack(self.bank, page)[0], stats["chars"])
            self.assertEqual(page["rows"][0], self.rows[0])

    def test_repeat_can_precede_earlier_literal(self):
        text = "Long repeated line " + ("abcd" * 30)
        bank = {f"u{i}": [[0, len(text), text]] for i in (1, 2, 3)}
        rows = [[k, 0, 0, len(text)] for k in ("u2", "u3")]
        initial = lengths(bank, rows)
        offer = {"pairs": [(("u2", 0), ("u1", 0))], "joint": [0]}
        page, stats = add(bank, rows, offer, False, initial)
        self.assertEqual(stats["chars"], initial[0] + 6)
        self.assertEqual(set(unpack(bank, page)[2]), set(bank))
