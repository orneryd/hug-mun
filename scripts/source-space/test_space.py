"""Layout and admission checks with no benchmark answers."""

from unittest import TestCase

from fit import union
from reading import cost, margins, print_page, repack, unpack_page


def entry(text, flag=False):
    return [0, len(text), text, None, flag]


class TestSpace(TestCase):
    def setUp(self):
        self.bank = {
            "u1": [entry("The repair"), entry("took 2 hours")],
            "u2": [entry("a general example of prose")],
        }
        self.rows = [["u1", 0, 0, 10], ["u2", 0, 0, 17]]
        self.obs = {"u1": [[], [[5, 12]]], "u2": [[]]}
        self.links = [["u1", 0, 1]]

    def test_complete_both_ends(self):
        self.rows[0][3] = 6
        page, stats = repack(self.bank, self.obs, self.rows, self.links, "", "fixed")
        self.assertEqual(stats["used"], 1)
        cost_, _, view = unpack_page(self.bank, page)
        self.assertEqual(view["u1"], [(0, 10, "The repair"), (0, 12, "took 2 hours")])
        self.assertEqual(cost_, stats["chars"])
        self.assertEqual(cost_, cost("fixed", 3) + 10 + 12 + 17)

    def test_boundary(self):
        full = self.rows[:1] + [["u1", 1, 0, 12]] + self.rows[1:]
        cap = cost("usual", 3) + 10 + 12 + 17
        fit, stats = repack(
            self.bank, self.obs, self.rows, self.links, "", "trim", cap - 2
        )
        self.assertEqual(stats["used"], 1)
        self.assertEqual(fit[-1], ["u2", 0, 2, 17])
        self.assertEqual(stats["chars"], cap - 2)
        old, stats = repack(
            self.bank, self.obs, self.rows, self.links, "", "trim", cap - 3
        )
        self.assertEqual(old, self.rows)
        self.assertEqual(stats["trimmed"], 0)
        full2, stats = repack(self.bank, self.obs, full, self.links, "", "trim", cap)
        self.assertEqual(full, full2)
        self.assertEqual(stats["offered"], 0)

    def test_preserve(self):
        key = ("u2", 0)
        subset = {key: self.rows[-1]}

        def cuts():
            return margins(self.bank, self.obs, subset, set(), set())

        self.assertEqual(len(cuts()), 1)
        self.assertFalse(margins(self.bank, self.obs, subset, {key}, set()))
        self.assertFalse(margins(self.bank, self.obs, subset, set(), {"general"}))
        self.obs["u2"][0] = [[0, 2]]
        self.assertFalse(cuts())
        self.obs["u2"][0] = []
        for text, flag in [
            ("a general example of prose", True),
            ("a general example", False),
            ("a general 5 apples test", False),
            ("not a guarantee of repair", False),
        ]:
            self.bank["u2"][0] = entry(text, flag)
            self.assertFalse(cuts())

    def test_source_handles(self):
        text = "🚲\r\nβ"
        bank = {"u1": [entry(text) for _ in range(37)]}
        rows = [["u1", j, 0, len(text)] for j in range(37)]
        for m in ("usual", "fixed", "lines"):
            body, view = print_page(bank, rows, m, 32000)
            self.assertEqual(len(body), cost(m, 37) + 37 * len(text))
            self.assertEqual(view["u1"], [(0, len(text), text)] * 37)
            if m == "fixed":
                self.assertIn("\n10🚲␍␊β\n", body)
            with self.assertRaises(AssertionError):
                print_page(bank, rows, m, len(body) - 1)
            with self.assertRaises(AssertionError):
                print_page(bank, rows + rows[-1:], m, 32000)
        with self.assertRaises(AssertionError):
            cost("fixed", 1297)
        with self.assertRaises(AssertionError):
            print_page({"u1": [entry("␊")]}, [["u1", 0, 0, 1]], "lines", 100)

    def test_union(self):
        other = ["u2", 0, 1]
        self.assertEqual(
            union(self.rows, self.links, self.links + [other, ["u3", 0, 1]]),
            self.links + [other],
        )

    def test_missing_or_unreadable_link(self):
        from more_links import available, reachable

        choices = {"u1": (0, 1)}

        def execute(req):
            self.assertTrue(req["LinksOnly"])
            self.assertEqual(req["Cut"], 2)
            self.assertEqual(req["Links"], [["a2", "a1"]])
            self.assertEqual(req["Evidence"]["a2"][0]["Raw"], "2 hours")
            return {"Live": [], "Flat": None, "Checked": 0}

        self.obs["u1"][1] = [[5, 12, "s@3600", "2", ["repair"]]]
        self.assertEqual(reachable(execute, self.bank, self.obs, choices), [])
        self.assertEqual(
            available(self.bank, self.rows, self.links)["Pair"], self.links
        )
        self.assertEqual(available(self.bank, self.rows[1:], self.links)["Pair"], [])
