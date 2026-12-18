import unittest

from fields_trial import query
from joint_refs import hide, tokens
from partial_trial import check, choices, compatible, graph, link, resolve, verify


def row(t, text):
    return query("scope", text) | {"turn": t}


def item(t, text):
    return {
        "turn": t,
        "scope": "scope",
        "lo": 0,
        "hi": len(text),
        "text": hide(text),
        "words": tokens(hide(text)),
        "row": row(t, text),
    }


class PartialTests(unittest.TestCase):
    def test_unknown_and_contradiction(self):
        a = row(7, "Alex mailed three blue parcels on April 1, 2025.")
        b = row(2, "Alex mailed 3 blue parcels on April 1, 2025 at dawn.")
        q = a | {"turn": 0, "actor": ""}
        self.assertTrue(compatible(q, b))
        self.assertTrue(compatible(q, b | {"actor": "jo"}))
        self.assertEqual(check(q, a, b, 2, False), [True, False, True, True])
        cases = []
        for field, value in {
            "actor": "jo",
            "scope": "s",
            "action": "hold",
            "object": "box",
            "count": 4,
            "year": 2024,
            "day": 2,
            "month": 3,
            "plan": True,
            "safe": False,
            "relation": "by",
        }.items():
            c = b | {field: value}
            self.assertFalse(compatible(a, c), field)
            cases.append({"q": a, "a": c, "b": b, "overlap": 2, "copy": False})
        for c, n, copied in [(b, 2, True), (b, 1, False), (b | {"turn": 7}, 2, False)]:
            self.assertFalse(check(q, a, c, n, copied)[2])
            cases.append({"q": q, "a": a, "b": c, "overlap": n, "copy": copied})
        verify(cases, [])

    def test_realizable_unique_chain(self):
        # The earlier event was reported later. The supporting turns are
        # additional mentions of the same fully specified observations.
        first = "Alex mailed blue parcels on April 1, 2025"
        last = "Sam opened blue parcels on April 4, 2025"
        rows = [
            item(6, first),
            item(7, first + " at dawn"),
            item(2, last),
            item(3, last + " at home"),
        ]
        checks = []

        def find(text):
            return choices(text, query("scope", text) | {"actor": ""}, rows, checks)

        a, b = find(first), find(last)
        self.assertEqual([len(a), len(b)], [2, 2])
        windows = []
        options = graph(a, b, windows)
        self.assertEqual(len(options), 4)
        self.assertEqual(windows[0]["alternatives"], 1)
        self.assertEqual(resolve(**windows[0]), 3)
        self.assertFalse(link(a[0]["row"], b[0]["row"]))
        rows.append(item(9, first.replace("Alex", "Jo")))
        graph(find(first), b, windows)
        self.assertIsNone(resolve(**windows[-1]))
        graph(b, a, windows)
        self.assertIsNone(resolve(**windows[-1]))
        for changes in [
            {"left": 0},
            {"right": 2},
            {"left": 7, "right": 7},
            {"a": windows[0]["a"] | {"plan": True}},
            {"a": windows[0]["a"] | {"precision": "month-day"}},
        ]:
            windows.append(windows[0] | changes)
            self.assertIsNone(resolve(**windows[-1]))
        verify(checks, windows)

    def test_no_chain_from_duplicate(self):
        text = "We ordered blue parts on May 2, 2024."
        checks = []
        hits = choices(
            text, query("scope", text), [item(3, text), item(4, text)], checks
        )
        self.assertEqual([r["support"] for r in hits], [[], []])
        verify(checks, [])
