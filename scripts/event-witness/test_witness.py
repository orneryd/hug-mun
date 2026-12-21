import unittest

from contribution import request
from cover import select

from admission import rows
from bound_fields import masks_for, project


class Witness(unittest.TestCase):
    q = request("When was the bike repaired at the station?")
    text = "The bike was repaired at the station Monday."

    def swap(self, docs):
        index = {
            k: project([r for _, r in rs], self.q[0], "test") for k, rs in docs.items()
        }
        index["new"] = project(
            [
                r
                for _, r in rows(
                    "new",
                    "The bike was repaired at the station Wednesday. New contact.",
                )
            ],
            self.q[0],
            "test",
        )
        masks, _, stats = masks_for(self.q, index, index, {"old"})
        return {
            a: bool(m["old"] & ~sum_masks(m, docs)) for a, m in masks.items()
        }, stats

    def test_scattered(self):
        docs = {
            k: list(rows(k, v))
            for k, v in {"old": "Bike. Station.", "x": "Bike.", "y": "Station."}.items()
        }
        gaps, _ = self.swap(docs)
        self.assertFalse(gaps["cover"])
        self.assertTrue(gaps["single"])

    def test_repeated_unlinked_event(self):
        gaps, _ = self.swap({k: list(rows(k, self.text)) for k in ("old", "other")})
        self.assertFalse(gaps["single"])
        self.assertTrue(gaps["event"])

    def test_same_dated_action_different_origin(self):
        text = "Mara repaired the bike at the station on 2026-12-01."
        gaps, _ = self.swap({k: list(rows(k, text)) for k in ("old", "other")})
        self.assertFalse(gaps["event"])
        self.assertTrue(gaps["bound"])

    def test_quote_and_echo(self):
        prior = list(rows("old", self.text))
        for prefix, expected in [("> ", False), ("", True)]:
            reply = list(rows("other", prefix + self.text, "old", False, prior))
            gaps, _ = self.swap({"old": prior, "other": reply})
            self.assertFalse(gaps["event"])
            self.assertEqual(gaps["bound"], expected)
            self.assertTrue(gaps["pinned"])

    def test_ambiguous(self):
        earlier = list(rows("u", self.text + " " + self.text))
        [(_text, r)] = rows("a", "> " + self.text, "u", False, earlier)
        self.assertEqual(r[3][0], "a")
        self.assertEqual(r[2][0], "local")

    def test_correction(self):
        earlier = list(rows("u", self.text))
        [(_, r)] = rows("a", "Correction, Tuesday.", "u", False, earlier)
        self.assertEqual(r[4], "revision")
        self.assertNotEqual(r[2], earlier[0][1][2])
        self.assertEqual(earlier[0][0], self.text)

    def test_chain(self):
        a = list(rows("a", self.text))
        b = list(rows("b", self.text, "a", True, a))
        c = list(rows("c", self.text, "b", True, b))
        self.assertEqual(c[0][1][3], a[0][1][3])
        relay = list(rows("r", "Someone said it was fixed.", "a", True, a))
        self.assertEqual(relay[0][1][4], "relay_mention")
        self.assertEqual(relay[0][1][3][0], "r")

    def test_scope(self):
        record = next(iter(rows("u", self.text)))[1]
        self.assertNotEqual(
            project([record], self.q[0], "a")[0][:2],
            project([record], self.q[0], "b")[0][:2],
        )

    def test_swap_with_quote(self):
        q = request("When was the bike repaired at the station and who paid?")
        old = list(rows("old", self.text))
        new = list(rows("new", "> " + self.text + " Mara paid.", "old", False, old))
        index = {
            k: project([r for _, r in v], q[0], "test")
            for k, v in {"old": old, "new": new}.items()
        }
        masks, reward, _ = masks_for(q, index, index, {"old"})
        for a, expected in [("bound", ["new"]), ("pinned", [])]:
            take, _, _ = select(
                [],
                ["old"],
                ["new"],
                masks[a],
                reward,
                {"old": 2, "new": 1},
                {"old": 7, "new": 9},
                2,
                9,
            )
            self.assertEqual(take, expected)


def sum_masks(m, docs):
    out = 0
    for k in docs:
        if k != "old":
            out |= m[k]
    return out
