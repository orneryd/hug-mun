import unittest
from datetime import date

from neighbor_audit import references
from neighbor_links import STORIES, collect, timeline
from neighbor_trial import accept, attach, decide, proof


def candidates(i):
    raw = list(enumerate(STORIES[i], 1))
    rows, _ = collect(
        "demo", "collected rental keys", timeline(raw, dict(raw)), 1 if i == 6 else 0
    )
    return [r | {"vote": "A"} for r in rows]


class NeighborTest(unittest.TestCase):
    def test_paths(self):
        day = date(2024, 3, 6).toordinal()
        for i in (0, 5, 6, 10):
            self.assertEqual(accept(candidates(i)[0]), day)
        for i in (1, 2, 3, 4):
            self.assertIsNone(accept(candidates(i)[0]))
        self.assertFalse(candidates(9))
        self.assertEqual(candidates(10)[0]["kind"], "far")
        self.assertGreater(candidates(6)[0]["event"], candidates(6)[0]["source"])
        self.assertIsNone(accept(candidates(8)[0] | {"vote": "P"}))

    def test_unseen_gap(self):
        raw = list(enumerate(STORIES[5], 1))
        self.assertEqual(
            collect(
                "a",
                "collected rental keys",
                timeline(raw, {1: raw[0][1], 3: raw[2][1]}),
                0,
            ),
            ([], 0),
        )

    def test_disagreement(self):
        a, b = candidates(7)
        self.assertEqual(decide([a, b])[1], [None, None])
        self.assertEqual(decide([a, b | {"vote": "X"}])[1], [a["day"], None])
        self.assertEqual(decide([a, a])[1], [a["day"], a["day"]])

    def test_adversarial_replay(self):
        r = candidates(0)[0]
        variants = [
            r | {k: v}
            for k, v in (
                ("scope", ""),
                ("sourceScope", "other"),
                ("source", 0),
                ("event", 0),
                ("day", 0),
                ("day", 3652060),
                ("kind", "self"),
                ("kind", "far"),
                ("witness", False),
                ("clean", False),
                ("want", "P"),
                ("vote", "R"),
                ("vote", "X"),
            )
        ]
        self.assertFalse(any(map(accept, variants)))
        sets = [[x] for x in variants] + [
            [],
            candidates(7),
            [r | {"want": "P", "vote": "P"}],
        ]
        self.assertEqual(proof("Neighbor", sets), list(map(decide, sets)))

    def test_preserve(self):
        x = candidates(0)[0]
        base = {"scope": "demo", "dayA": 0, "dayB": 0}
        refs = ["collected keys", "collected keys"]
        self.assertEqual(attach(base, refs, {"A": [x], "B": [x]}), (base, {}))
        old = base | {"dayA": 1, "turnA": 9, "planA": True}
        self.assertEqual(attach(old, refs, {"A": [x], "B": [x]}), (old, {}))
        self.assertEqual(attach(old, refs, {"A": [x]}), (old, {}))
        self.assertEqual(attach(base, refs, {"A": [x]})[0]["dayA"], x["day"])

    def test_references(self):
        self.assertIsNone(references({"time_points": ["April 1", "May 1, 2024"]}))
        self.assertIsNone(
            references({"time_points": ["April 31, 2024", "May 1, 2024"]})
        )
        self.assertEqual(
            references({"time_points": ["2024-03-01", "2024-03-06"]}), [738946, 738951]
        )
