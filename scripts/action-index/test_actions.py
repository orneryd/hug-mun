from unittest import TestCase

from reading import print_page

from action_bank import actions, mentions
from choose import allocate, ranked
from fanout import offers, search


def span(text, qualified=False):
    return [0, len(text), text, None, qualified, []]


class TestActionIndex(TestCase):
    def setUp(self):
        self.bank = {
            "u1": [
                span("Bike repair"),
                span("🚲 booked on Monday", True),
                span("They repaired it."),
                span("I paid."),
                span("I inspected it."),
            ],
            "u2": [span("A receipt"), span("general discussion in the morning")],
        }
        self.index = {
            k: [mentions(row[2]) for row in rows] for k, rows in self.bank.items()
        }
        self.obs = {k: [[] for _ in rows] for k, rows in self.bank.items()}
        self.first = [[k, 0, 0, len(rows[0][2])] for k, rows in self.bank.items()]
        self.item = {
            "pairs": [["u1", 0, 1, 0, 1], ["u1", 0, 2, 0, 0], ["u1", 0, 4, 1, 0]],
            "joint": [1, 2, 0],
            "flat": [0, 1, 2],
        }

    def test_mentions(self):
        a = actions(self.bank, self.index, "u1", 1)
        self.assertEqual(
            (a[0]["Start"], a[0]["Raw"], a[0]["Predicate"], a[0]["Qualified"]),
            (2, "booked", "book", True),
        )
        multi = mentions("Mara paid for the bike and reported the loss.")
        self.assertEqual([r[2] for r in multi], ["pay", "report"])
        self.assertNotIn("bike", multi[1][4])
        self.assertEqual(mentions("something during anything"), [])

    def test_multiple_and_order(self):
        opts = offers(
            self.bank,
            self.index,
            self.obs,
            {"u1": [], "u2": []},
            self.first,
            "bike repair",
            {},
            {"u1": 1, "u2": 0},
        )
        self.assertEqual(len(opts), 3)
        self.assertEqual(len({r[2] for r in opts}), 3)
        self.assertEqual([p[2] for p in ranked(self.item, "one")], [2])
        self.assertEqual([p[2] for p in ranked(self.item, "plain")], [1, 2, 4])
        self.assertEqual([p[2] for p in ranked(self.item, "explicit")], [2, 1])

    def test_no_implicit_fallback(self):
        item = dict(self.item, joint=[])
        page, stats, used = allocate(
            self.bank, self.obs, self.first, item, "Pair", "bike"
        )
        self.assertEqual((page["rows"], stats["used"], used), (self.first, 0, []))
        self.assertEqual(len(ranked(item, "plain")), 3)

    def test_shared_anchor_charged_once(self):
        page, stats, used = allocate(
            self.bank, self.obs, self.first, self.item, "Pair", "bike"
        )
        self.assertEqual(len(used), 3)
        self.assertEqual(len(page["rows"]), 5)
        self.assertEqual(stats["further"], 2)
        self.assertEqual(
            stats["chars"], len(print_page(self.bank, page["rows"], "lines", 32000)[0])
        )

    def test_no_partial_eviction(self):
        rows = self.first + [["u2", 1, 0, len(self.bank["u2"][1][2])]]
        cap = len(print_page(self.bank, rows, "lines", 32000)[0])
        unchanged, stats, _ = allocate(
            self.bank, self.obs, rows, self.item, "append", "bike", cap
        )
        self.assertEqual(unchanged["rows"], rows)
        self.assertEqual(stats["freed"], 0)
        _, stats, _ = allocate(
            self.bank, self.obs, rows, self.item, "Pair", "bike", cap
        )
        self.assertEqual(stats["displaced"], 1)
        self.assertGreater(stats["used"], 0)
        for guard in ("measured", "qualified", "keyword"):
            self.obs["u2"][1] = [1] if guard == "measured" else []
            self.bank["u2"][1][4] = guard == "qualified"
            page, stats, _ = allocate(
                self.bank,
                self.obs,
                rows,
                self.item,
                "Pair",
                "morning" if guard == "keyword" else "bike",
                cap,
            )
            self.assertEqual(page["rows"], rows)

    def test_mismatched_projection(self):
        with self.assertRaises(AssertionError):
            search(
                lambda _: {"Live": []},
                self.bank,
                self.index,
                self.obs,
                self.item["pairs"],
                "bike",
                [1],
                lambda _: [1],
            )
