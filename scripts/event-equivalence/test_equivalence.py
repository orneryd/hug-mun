from itertools import combinations
from unittest import TestCase

from chain import classify
from coverage_check import alternatives
from pairs import clean
from rules import choose, reject
from shortlist import SEQUENCE


def frame(
    action="repair",
    actor="mara",
    object_name="bike",
    pending=False,
    negative=False,
    times=(),
):
    return {
        "events": [
            {
                "action": action,
                "actor": [actor] if actor else [],
                "object": [object_name],
                "pending": pending,
                "negative": negative,
            }
        ],
        "times": times,
    }


class Gates(TestCase):
    def test_independent_fields(self):
        self.assertEqual(reject(frame(), frame()), "")
        self.assertEqual(reject(frame(), frame(actor="lisa")), "actor")
        self.assertEqual(reject(frame(), frame(object_name="car")), "object")
        self.assertEqual(reject(frame(), frame(pending=True)), "pending")
        self.assertEqual(reject(frame(), frame(negative=True)), "negative")
        self.assertEqual(reject(frame(), frame(actor="")), "")
        self.assertEqual(reject(frame(action="ride"), frame(actor="lisa")), "")
        for x, y in [("2020", "2021"), ("monday", "tuesday"), ("12:00", "12:30")]:
            self.assertEqual(reject(frame(times=[x]), frame(times=[y])), "time")
        self.assertEqual(reject(frame(times=["monday"]), frame(times=["2020"])), "")

    def test_source_fallback(self):
        rows = [
            {
                "name": "q",
                "i": 1,
                "arm": "direct",
                "turn": "u1",
                "span": j,
                "rank": j,
                "forward": j,
                "veto": "negative" if j else "",
                "guard": 0,
            }
            for j in range(2)
        ]
        picks = choose(rows)
        self.assertEqual(
            [(r["rank"], r["fallback"]) for r in picks],
            [(0, 0), (1, 0), (0, 1), (0, 1)],
        )
        self.assertEqual(alternatives([(0.1, False), (0.9, True)])["veto"], 0)
        self.assertEqual(alternatives([(0.1, False), (0.9, True)])["cosine"], 1)
        self.assertEqual(alternatives([(0.1, True), (0.9, True)])["fallback"], 1)

    def test_clean(self):
        self.assertEqual(clean("LLM response should mention: Main goal"), "Main goal")
        self.assertEqual(clean("1. **Main goal**"), "Main goal")
        self.assertEqual(clean("2005 happened."), "2005 happened.")
        self.assertTrue(SEQUENCE.search("the chronological list"))
        self.assertFalse(SEQUENCE.search("disorder"))

    def test_joint_intersection(self):
        edges = {}
        for h, (a, b) in enumerate(combinations("abc", 2)):
            edges[a, b] = edges[b, a] = {h}
        self.assertEqual(set(classify("abc", edges).values()), {"separate"})
        for witnesses in edges.values():
            witnesses.add(3)
        self.assertEqual(set(classify("abc", edges).values()), {"shared"})
        self.assertEqual(
            classify(
                "abc",
                {("a", "b"): {1}, ("b", "a"): {1}, ("b", "c"): {2}, ("c", "b"): {2}},
            ),
            {("a", "b", "c"): "impossible"},
        )

    def test_dense_lookup_uses_source_id(self):
        from four import pick

        bank = {
            "u1": [[0, 4, "bike"]],
            "u2": [[0, 9, "bike ride"]],
            "u3": [[0, 8, "new bike"]],
        }
        rows = [["u1", 0, 0, 4], ["u2", 0, 0, 9], ["u3", 0, 0, 3]]
        sim = {"u1": 0.1, "u2": 0.9, "u3": 0.2}
        lexical, q, a, more = pick(bank, rows, {"bike"}, sim, sim)
        self.assertEqual(lexical, rows[:2])
        self.assertEqual(q, a)
        self.assertEqual(q[0], rows[0])
        self.assertIn(rows[2], more)
