import unittest

from role_epochs import distinct_roles


class GroupTests(unittest.TestCase):
    def test_duplicate_slot(self):
        x = {
            "event": "e",
            "role": 4,
            "origin": 1990,
            "slot": 0,
            "since": 1,
            "day": "--03-01",
        }
        y = x | {"slot": 1}
        distinct = [x, x | {"role": 2}, x | {"origin": 1991}, x | {"event": "f"}]
        self.assertEqual(distinct_roles([x, y, *distinct[1:]]), distinct)
        with self.assertRaises(ValueError):
            distinct_roles([x, y | {"day": "--03-02"}])

    def test_no_cross_turn_context(self):
        from attach_infer import contexts
        from group_dates import chunks, packet

        text = "She finished packing on April 2 before the April 8 deadline."
        rows = [
            ("home", 1, stamp, words, text, None) for stamp, words in contexts(text)
        ]
        group = next(chunks(rows))
        req, _, words, _ = packet(group)
        self.assertEqual([x for x in words if x.startswith("D")], ["D1", "D2"])
        self.assertNotIn("April", req["input"])
        self.assertNotIn("home", req["input"])
        self.assertEqual(len(group), 2)
        long = "On May 4 " + "work " * 70 + "and on May 6."
        rows = [("home", 1, s, w, long, None) for s, w in contexts(long)]
        self.assertEqual([len(g) for g in chunks(rows)], [1, 1])

    def test_shared_evidence(self):
        from group_panel import contested
        from neighbor_trial import proof

        x = {"date": 4, "action": 1, "cue": 1, "event": 2, "link": 3, "kind": 2}
        y = x | {"date": 8}
        observations = [
            x,
            y,
            y | {"kind": 5},
            y | {"link": 7},
            y | {"event": 3},
            y | {"cue": 4},
            y | {"action": 2},
        ]
        self.assertEqual(
            [contested(x, [o]) for o in observations],
            [False, True, False, False, False, False, False],
        )
        f = {
            "kind": 2,
            "localAction": True,
            "anchored": True,
            "veto": False,
            "support": True,
        }
        trials = [{"x": x, "pool": [x, o], "evidence": f} for o in observations]
        self.assertEqual(proof("JointTime", trials), [2, 0, 2, 2, 2, 2, 2])

    def test_repeated_literal_is_unknown(self):
        from group_words import encode_choice, locate, resolve, vocabulary

        tokens = ["arrived", "at", "Quay", "at", "noon"]
        self.assertEqual(locate(tokens, [1, 2, 3, 4, 5], "at"), 0)
        self.assertEqual(locate(tokens, [3, 4, 5], "at"), 4)
        v = vocabulary(tokens, [0, 1, 2, 3, 4, 5])
        req = {"text": {"format": {"schema": {"properties": {"a": v, "b": v}}}}}
        self.assertEqual(
            resolve(req, encode_choice(req, "arrived|")), {"a": "arrived", "b": ""}
        )

    def test_clock(self):
        from group_dispatch import TOKENS, clock, reading
        from neighbor_trial import proof

        words = TOKENS.findall("Two minutes ago at 9:10")
        self.assertEqual(reading(words, 1, 12), 10)
        self.assertEqual(reading(words, 1, 1), -1)
        self.assertEqual(reading(words, 2, 12), -1)
        self.assertEqual(reading(words, 5, 12), 10)
        cases = [
            {"estimate": e, "supported": s, "receipt": t, "cited": c}
            for e in range(5)
            for s in range(5)
            for t in range(5)
            for c in [False, True]
        ]
        self.assertEqual(proof("JointTime", cases), [clock(c) for c in cases])
        self.assertEqual(
            clock({"estimate": 2, "supported": 0, "receipt": 2, "cited": True}), 0
        )
