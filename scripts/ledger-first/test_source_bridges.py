import io
import unittest

from bridge_graph import eligible
from source_bridges import Index, allocate
from timeline_axes import keywords


def make(*messages):
    bank = {f"u{i}": [(0, len(body), body)] for i, body in enumerate(messages, 1)}
    return Index(bank, {k: i for i, k in enumerate(bank, 1)})


class SourceTests(unittest.TestCase):
    def test_original_terms(self):
        idx = make("red bike orchard", "red orchard", "green coat")
        p = keywords("red bike")
        self.assertEqual(
            list(idx.proposals([p, p], ["u1"])), [(("u1", 0), [(("u2", 0), 1, 1)])]
        )
        self.assertEqual(list(idx.proposals([p], ["u3"])), [])
        self.assertEqual(list(idx.proposals([p, keywords("orchard coat")], ["u1"])), [])

    def test_relaxed(self):
        idx = make("red bike orchard picnic", "orchard picnic")
        self.assertEqual(
            list(idx.proposals([keywords("red bike")], ["u1"])),
            [(("u1", 0), [(("u2", 0), 0, 2)])],
        )
        idx = make("red bike orchard", "orchard picnic")
        self.assertEqual(list(idx.proposals([keywords("red bike")], ["u1"])), [])

    def test_prevent_common_and_self(self):
        idx = make("red bike orchard", "red orchard", "red orchard")
        self.assertEqual(list(idx.proposals([keywords("red bike")], ["u1"])), [])
        self.assertEqual(
            idx.traverse({"t": ([], [])}, None, None, 0, io.StringIO()),
            {"t": ([], [], [])},
        )
        a = {"report": 5, "seen": 10}
        b = {"report": 7, "seen": 8}
        self.assertFalse(eligible(a, a, 100, 1, 1))
        self.assertFalse(eligible(a, b, 9, 1, 1))
        self.assertFalse(eligible(b, a, 9, 1, 1))
        self.assertTrue(eligible(a, b, 10, 1, 1))
        self.assertTrue(eligible(a, b, 10, 0, 2))
        self.assertFalse(eligible(a, b, 10, 0, 1))
        self.assertFalse(eligible(a, b, 10, 2, 0))

    def test_assertions_cannot_pool(self):
        idx = Index(
            {
                "u1": [(0, 3, "red"), (4, 16, "bike orchard")],
                "u2": [(0, 11, "red orchard")],
            },
            {"u1": 1, "u2": 2},
        )
        self.assertEqual(list(idx.proposals([keywords("red bike")], ["u1"])), [])

    def test_protected_prefix(self):
        idx = make(*(["red bike"] * 100))
        prior = list(idx.bank)[:97]
        rows, traces = allocate(
            idx.bank,
            prior,
            ([["u99"]], [["u98", "u99"]], ["red bike"]),
            ["red bike"],
            [],
        )
        self.assertEqual(traces[0][1], prior[:96] + ["u99"])
        self.assertEqual(traces[1][1], prior[:96] + ["u98"])
        self.assertEqual({x[0] for x in rows["source"]}, set(prior[:96] + ["u99"]))
        self.assertEqual(rows["source"], rows["open"])
