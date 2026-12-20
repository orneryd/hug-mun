import unittest
from itertools import product

from event_precision import decide, evidence, inspect, verify
from precision_routes import feasible, landmark
from qualifier_scope import reading


class PrecisionTests(unittest.TestCase):
    def test_product(self):
        rows = []
        for stated, occurs, full, t, p in product(
            (False, True), (False, True), (False, True), range(3), range(3)
        ):
            e = evidence(stated, occurs, t, p, full)
            for ws in ([], [[]], [[True, False], [False, True]], [[True, True]]):
                rows.append([e, ws])
                act = stated and occurs
                self.assertEqual(
                    decide(e, ws),
                    [
                        act,
                        act and full and t == 2,
                        act and p == 2,
                        bool(act and t and p and ws == [[True, True]]),
                    ],
                )
        verify(rows)

    def test_independent_coordinates(self):
        for subject, place, time in product(
            ("Mara", "Mara might have", "Mara never", "If Mara"),
            ("at", "near"),
            ("on", "around"),
        ):
            words = (
                f"{subject} repaired the bicycle {place} Birch {time} TARGET .".split()
            )
            ptr = words.index("repaired") + 1
            code = {"action": [ptr], "place": [words.index("Birch") + 1]}
            c = {
                "lo": 1,
                "hi": len(words),
                "role": "occurred",
                "state": "stated",
                "action": ptr,
                "predicate": ptr,
                "cue": words.index("TARGET"),
            }
            e = inspect(words, c, code, {}, reading(True, []), False)
            act = subject == "Mara"
            self.assertEqual(
                decide(e | {"full": True})[:3],
                [act, act and time == "on", act and place == "at"],
            )
            self.assertFalse(decide(e)[1])

    def test_date_objection(self):
        words = ["Mara", "repaired", "it", "near", "Birch", "on", "TARGET", "."]
        c = {
            "lo": 1,
            "hi": 8,
            "role": "occurred",
            "state": "stated",
            "action": 2,
            "predicate": 2,
            "cue": 6,
        }
        code = {"action": [2], "place": [5]}
        for role in ("scheduled", "requested", "occurred"):
            for target in (0, 1, 2):
                r = reading(True, [{"target": target, "witnessed": True}])
                m = {"lo": 1, "hi": 8, "action": "clear", "date": "clear"}
                e = inspect(words, c | {"role": role}, code, m, r, True)
                self.assertEqual(
                    decide(e | {"full": True})[:3],
                    [role == "occurred" and target == 2, False, False],
                )

    def test_destination_and_ambiguous_sites(self):
        places = {"Birch": "B", "Depot": "D"}
        for text, expected in [
            ("At Birch moving toward Depot", ("B", 2)),
            ("Near Birch", ("B", 1)),
            ("Birch or Depot", ("", 0)),
            ("moving to the Depot", ("", 0)),
            ("possibly near Birch", ("", 0)),
        ]:
            self.assertEqual(landmark(text.split(), places), expected)

    def test_common_location_and_cutoff(self):
        obs = {
            "minute": 4,
            "received": 5,
            "pattern": "?????",
            "e": evidence(True, True, 1, 1),
        }
        anchors = [("v1", "A2345", "A", 3, 3), ("v1", "A2345", "B", 5, 6)]
        dist = {(a, b): 0 if a == b else 4 for a, b in product("AB", repeat=2)}
        rows = []
        self.assertEqual(feasible(obs, anchors, dist, 5, "AB", 1, rows), [1])
        self.assertEqual(feasible(obs, anchors, dist, 6, "AB", 1, rows), [])
        self.assertIsNone(
            feasible(
                obs | {"e": evidence(True, True, 0, 1)}, anchors, dist, 5, "AB", 1, rows
            )
        )
        verify(rows)
