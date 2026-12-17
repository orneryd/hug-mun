"""Executable regressions for retroactive identity changes and split-safe retrieval."""

import unittest
from collections import Counter
from copy import deepcopy

from provisional import edit, graph, revision, stream
from provisional_history import certify, check
from provisional_read import permitted


def bikes():
    return stream(
        "test",
        "bike",
        [
            (i, f"e{i}.0", s, f, str(i))
            for i, (s, f) in enumerate(
                [
                    ("", False),
                    ("mountain", False),
                    ("", False),
                    ("road", False),
                    ("mountain", False),
                    ("road", True),
                    ("", False),
                ],
                1,
            )
        ],
        Counter(),
    )[0]


class TestProvisional(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        service = graph()
        cls.gate = staticmethod(service.__enter__())
        cls.addClassCleanup(service.__exit__, None, None, None)

    def test_intervene(self):
        check(self.gate, bikes())

    def test_split(self):
        t = bikes()
        t["windows"] = [[1, i] for i in range(8)]
        [out] = self.gate([t])
        self.assertEqual(out["retained"], list(range(1, 8)))
        views = out["views"]
        for i, v in enumerate(views):
            self.assertEqual([a is not None for a in v], [j < i for j in range(7)])
            self.assertFalse(any(a["named"] for a in v if a))
        self.assertEqual(views[3][:3], [views[3][1]] * 3)
        self.assertEqual(len({v["key"] for v in views[4][:4]}), 4)
        self.assertEqual(views[7][1], views[7][4])
        self.assertEqual(len({v["key"] for v in views[7]}), 6)

    def test_invalid_batch_no_partial_write(self):
        t = bikes()
        good = certify(t, 0, "A")
        second = certify(t, 1, "B")
        wrong = [
            good,
            edit("unknown", "A"),
            edit("e2.0", ""),
            edit("e2.0", "A", good["certificate"]),
        ]
        for k, v in (
            ("day", 0),
            ("scope", "wrong"),
            ("owner", "wrong"),
            ("kind", "wrong"),
            ("source", "e1.0"),
        ):
            bad = deepcopy(second)
            bad["certificate"]["context"][k] = v
            wrong.append(bad)
        wrong.extend(
            [edit("e2.0", "A", second["certificate"]), dict(second, certificate=None)]
        )
        bad = [revision(8, [good, e], "attempt") for e in wrong]
        bad += [
            revision(8, [good], "", 0),
            revision(8, [good], "empty", 2, 2),
            revision(8, [], "empty"),
            revision(7, [good], "duplicate"),
            revision(3, [good], "late"),
        ]
        t["windows"] = [[7, 100]]
        [before, after] = self.gate([t, dict(t, revisions=t["revisions"] + bad)])
        self.assertEqual(before, after)
        self.assertEqual(after["clock"], 7)

    def test_typed_key_and_future(self):
        t = bikes()
        first = certify(t, 0, "A")
        anon = edit("e2.0", "A")
        t["revisions"] = [revision(i, [first, anon], "test") for i in (1, 2)]
        t["windows"] = [[2, 1], [2, 2]]
        [out] = self.gate([t])
        self.assertEqual(out["retained"], [2])
        self.assertEqual(out["views"][0], [None] * 7)
        self.assertEqual(out["views"][1][:2], [first["target"], anon["target"]])
        self.assertNotEqual(*out["views"][1][:2])
        t["registry"]["sources"].append(t["registry"]["sources"][0])
        self.assertEqual(self.gate([t])[0]["count"], 0)

    def test_multiple_origins(self):
        paths = {
            "x": {"Turn": 1, "Earlier": "", "Later": "z"},
            "y": {"Turn": 3, "Earlier": "z", "Later": ""},
            "z": {"Turn": 2},
        }
        groups = {"x": ["bike", "a"], "y": ["bike", "b"], "z": ["bike", "b"]}
        self.assertFalse(permitted(paths, ["x"], groups))
        self.assertEqual(permitted(paths, ["x", "y"], groups), {"z"})
        self.assertEqual(permitted(paths, ["x"], {}), {"z"})
        paths["x"]["Turn"] = 2
        self.assertFalse(permitted(paths, ["x"], {}))
