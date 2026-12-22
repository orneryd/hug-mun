import unittest

from follow_role import gather, priorities
from index_events import Index
from scope_binding import decide, extract
from second_read import purchase


def repair(person, flags=()):
    s = person + " repaired the bike."
    p = len(person) + 1
    i = s.index("bike")
    return s, [[0, len(s), p, p + 8, "repair", [0, p - 1], [i, i + 4], list(flags)]]


def index(rows):
    return Index(
        {k: {"content": s} for k, (s, _) in rows.items()},
        {k: f for k, (_, f) in rows.items()},
    )


class SecondBindingTests(unittest.TestCase):
    def test_repetitions_and_partial(self):
        r = decide([("a", "c"), ("a", "b"), ("a", "b")], False)
        self.assertEqual(r, {"state": "unknown", "evidence": {"a": ["b", "c"]}})
        self.assertEqual(decide([], True)["state"], "unknown")
        self.assertEqual(decide([("a", "c")], True)["state"], "supported")

    def test_competing(self):
        self.assertEqual(decide([("a", "c"), ("b", "d")], False)["state"], "conflict")

    def test_earlier_and_unseen(self):
        rows = {
            "a": repair("Mara"),
            "b": repair("Lea"),
            "c": repair("She"),
            "d": repair("Lea"),
            "e": repair("Jo", ["negative_cue"]),
            "hidden": repair("Ben"),
        }
        counts, hits = gather(
            index(rows),
            extract(*repair("Who")),
            {"c"},
            {"a", "b", "d", "e"},
            {"a": 0, "b": 1, "c": 2, "d": 3, "e": 0},
            4,
        )
        self.assertEqual(counts["direct"], 0)
        self.assertEqual(counts["derived"], 1)
        self.assertEqual(set(hits), {"a", "b"})
        self.assertEqual(priorities(hits, {"a": 0, "b": 0}, {"b": 2}), ["b", "a"])
        self.assertEqual(priorities(hits, {}, {}, True), [])

    def test_no_duplicate_and_keep_alternatives(self):
        rows = {
            "a": repair("Mara"),
            "b": repair("Mara"),
            "c": repair("Lea"),
            "d": repair("Jo"),
        }
        counts, hits = gather(
            index(rows),
            extract(*repair("She")),
            {"a", "c"},
            {"b", "d"},
            dict.fromkeys(rows, 1),
            2,
        )
        self.assertEqual(counts["competing"], 1)
        self.assertEqual(set(hits), {"d"})
        self.assertEqual(set(hits["d"][0][-1]), {"mara", "lea"})

    def test_opaque_reference(self):
        t = "She repaired it."
        q = extract(t, [[0, len(t), 4, 12, "repair", [0, 3], [13, 15], []]])
        self.assertFalse(
            gather(index({"x": repair("Mara")}), q, set(), {"x"}, {"x": 0}, 1)[1]
        )

    def test_full_fees(self):
        costs = {"a": 2001, "b": 400, "z": 399}
        self.assertEqual(purchase(["a", "b"], 400, costs), ("b", None))
        self.assertEqual(purchase(["a", "b"], 1, costs), (None, None))
        self.assertEqual(purchase(["a", "b"], 1, costs, ["z"]), ("b", "z"))
        self.assertEqual(purchase(["a", "b"], 0, costs, ["z"]), (None, None))
