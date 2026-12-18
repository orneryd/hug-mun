"""Adversarial traversal and channel isolation checks."""

import unittest

from dual_graph import gate
from entity_check import channels
from entity_read import expansions


def path(field="start"):
    points = [
        {
            "scope": "s",
            "topic": "bike",
            "field": field,
            "id": str(n),
            "day": 0 if field == "report" else 20 - n,
            "turn": 9 - n if field == "report" else n + 1,
            "offset": n,
            "current": field != "report",
        }
        for n in range(4)
    ]
    return {
        "scope": "s",
        "topic": "bike",
        "field": field,
        "known": 9,
        "rank": 24,
        "head": "0",
        "path": points,
    }


class EntityTest(unittest.TestCase):
    def test_paths(self):
        ok = [path("start"), path("occurrence"), path("report")]
        bad = [
            path() | patch
            for patch in (
                {"scope": "t"},
                {"topic": "lamp"},
                {"field": "occurrence"},
                {"known": 2},
                {"rank": 25},
                {"rank": 0},
                {"head": "3"},
                {"path": []},
            )
        ]
        bad.append(path("invalid"))
        bad.append(path() | {"path": path()["path"] * 2})
        for field, patch in [
            ("start", {"current": False}),
            ("occurrence", {"id": "0"}),
            ("start", {"day": 20}),
            ("occurrence", {"day": 0}),
            ("report", {"turn": 9}),
            ("report", {"day": 2}),
            ("report", {"field": "start"}),
            ("report", {"scope": ""}),
        ]:
            item = path(field)
            item["path"][1].update(patch)
            bad.append(item)
        with gate("entity") as run:
            self.assertEqual(run(ok + bad), [True] * len(ok) + [False] * len(bad))

    def test_channels(self):
        row = {
            "Hybrid": [["x", 1 / 61 + 1 / 63, "rrf_hybrid", 1, 3, False]],
            "Lexical": ["y"],
            "Dense": ["x"],
        }
        selected = channels(row) | {
            "paths": {
                "x": {"start": ["a", "b"], "occurrence": ["c"], "report": ["d", "e"]},
                "y": {"report": ["f"]},
            }
        }
        self.assertEqual(
            expansions(selected, "Hybrid"),
            {
                "latest": {"a", "c"},
                "timeline": {"a", "b", "c"},
                "recent": {"d"},
                "mentions": {"d", "e"},
                "union": set("abcde"),
            },
        )
        self.assertEqual(expansions(selected, "Lexical")["union"], {"f"})
        for i, value in [(1, 0.01), (2, "vector"), (5, True)]:
            hit = row["Hybrid"][0].copy()
            hit[i] = value
            with self.assertRaises(AssertionError):
                channels(row | {"Hybrid": [hit]})
