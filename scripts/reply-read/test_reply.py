"""Check role separation, missing-term priority, eligibility and charging."""

import unittest

from cursor import wire
from read_slot import words

from compare_reply import reorder
from select_reply import choose, share, weights


class ReplyTests(unittest.TestCase):
    def packet(self, raw, query="chain", activity=None, cap=2048):
        vocabulary = {}
        bank = {}
        rows = []
        for i, (parent, reply) in enumerate(raw):
            u, a = "u" + str(i), "a" + str(i)
            rows.append([0, i, u, a, 0])
            for k, t in ((u, parent), (a, reply)):
                vocabulary[k] = words(t)
                rec = [k, k[0], None, t]
                bank[k] = rec, wire(rec)
        return choose(rows, bank, words(query), vocabulary, activity or {}, cap)

    def test_role(self):
        p = self.packet([("plain", "plain")] * 3 + [("chain", "chain")])
        self.assertEqual(p["changed"], 1)
        self.assertEqual(p["arms"]["size"], p["arms"]["missing"])
        self.assertEqual(p["arms"]["whole"]["opened"][-1], "u3")
        self.assertIsNone(p["decision"])

    def test_activity(self):
        for text, expected in (("gearbox", 0), ("repair", 1)):
            p = self.packet(
                [("plain", "plain")] * 3 + [("chain", text)],
                "chain repair",
                {"u3": words("chain")},
            )
            self.assertEqual(p["linked"], expected)
            if not expected:
                self.assertEqual(p["arms"]["activity"], p["arms"]["size"])

    def test_empty(self):
        p = self.packet([("a", "b")] * 9, "")
        for arm in ("whole", "missing", "symmetric", "activity", "remaining"):
            self.assertEqual(p["arms"][arm], p["arms"]["size"])

    def test_opened(self):
        p = self.packet([("plain", "chain")] * 3 + [("plain", "chain")])
        self.assertEqual(p["arms"]["remaining"], p["arms"]["size"])
        self.assertNotEqual(p["arms"]["remaining"], p["arms"]["missing"])

    def test_oversize(self):
        p = self.packet(
            [("plain", "chain" * 1000 + " chain")]
            + [("plain", "plain")] * 2
            + [("plain", "chain")],
            cap=512,
        )
        self.assertNotIn("a0", p["arms"]["remaining"]["opened"])
        self.assertEqual(p["arms"]["remaining"]["opened"][-1], "u3")
        self.assertLessEqual(p["arms"]["remaining"]["charged"], 512)

    def test_idf(self):
        w = weights({"repair", "chain"}, {1: {"repair"}, 2: {"repair", "chain"}})
        self.assertGreater(w["chain"], w["repair"])
        self.assertEqual(share({"chain", "repair"}, w, sum(w.values())), 1)
        self.assertEqual(share(set(), {}, 0), 0)

    def test_seed(self):
        raw = {
            k: {"text": t}
            for k, t in enumerate(("chain repair", "chain", "chain", "repair"))
        }
        order = [1, 2, 3]
        self.assertEqual(reorder(raw, 0, "whole", order, lambda k: b"x", 10), order)
        self.assertEqual(
            reorder(raw, 0, "remaining", order, lambda k: b"x", 10), [1, 3, 2]
        )
        self.assertEqual(
            reorder(raw, 0, "remaining", order, lambda k: b"ab" if k == 1 else b"x", 1),
            order,
        )

    def test_reserve(self):
        from cursor import pack

        from select_reply import reserve

        records = [
            [
                k,
                "user" if k in (1, 3, 4) else "assistant",
                None,
                "input" if k in (1, 3, 4) else "",
            ]
            for k in range(5)
        ]
        bank = {r[0]: (r, wire(r)) for r in records}
        self.assertEqual(len({len(p) for _, p in bank.values()}), 1)
        cap = 3 * len(bank[0][1])
        base = pack(bank, [(1,), (2,), (3,)], cap)
        got = reserve(bank, base, {1, 3, 4}, [(0,), (2,)], cap)
        self.assertEqual(got["opened"], [1, 3, 0])
        self.assertEqual(got["charged"], cap)
        self.assertEqual(base["opened"], [1, 2, 3])

    def test_gates(self):
        p = self.packet([("plain", "chain")] * 4)
        self.assertTrue(p["lead"])
        self.assertFalse(p["cue"])
        self.assertEqual(p["arms"]["lead"], p["arms"]["whole"])
        t = self.packet([("chain", "chain")] * 4)
        self.assertFalse(t["lead"])

    def test_retained_direction(self):
        raw = {
            k: {"text": t} for k, t in enumerate(("bicycle", "unrelated", "bicycle"))
        }
        encode = lambda k: wire([[k], [1] if k == 1 else [], [], []])
        self.assertEqual(reorder(raw, 0, "whole", [1, 2], encode, 20), [2, 1])
        self.assertEqual(reorder(raw, 0, "retain", [1, 2], encode, 20), [1, 2])

    def test_diagnostic(self):
        from compare_reply import diagnostic

        r = diagnostic(
            {"u", "a", "b"}, {"u"}, {"u": 0, "a": 0, "v": 1, "b": 1}, ["u", "v"]
        )
        self.assertEqual(r["paired"], 1)
        self.assertEqual(r["missing_reply_only"], 1)
        self.assertEqual(r["parent_open"], 1)
        self.assertEqual(r["missing_replies"], 2)
