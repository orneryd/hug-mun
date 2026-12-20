import unittest
from itertools import product

from role_match import compare, frame_score, local_frames, rank


def frame(
    actor="mara", action="repair", obj="bike", mods=(), days=(), risk=False, owner=False
):
    return [actor, action, obj, list(mods), list(days), risk, owner]


class RoleCases(unittest.TestCase):
    def test_all_role_combinations(self):
        for a, v, o, b, w, p in product(("", "mara", "june"), repeat=6):
            q = frame(a, v, o)
            e = frame(b, w, p)
            ok = frame_score([q], [e], True)[3]
            self.assertEqual(ok, bool(a and v and o and (a, v, o) == (b, w, p)))

    def test_qualifiers(self):
        for same, owner, no_query, no_source in product((False, True), repeat=4):
            q = frame(risk=no_query, owner=owner)
            e = frame(risk=no_source)
            self.assertEqual(
                compare(q, e, same)[2],
                (same or not owner) and not (no_source or no_query),
            )
        self.assertFalse(compare(frame("@speaker"), frame("@speaker"), False)[2])
        self.assertFalse(compare(frame(mods=["green"]), frame(mods=["blue"]), True)[2])
        self.assertFalse(compare(frame(days=["monday"]), frame(), True)[2])
        self.assertTrue(compare(frame(), frame(days=["friday"]), True)[2])

    def test_arguments_cannot_be_pooled(self):
        self.assertEqual(
            frame_score([frame()], [frame(obj="door"), frame("other")], True),
            (2, 0, True, False),
        )
        self.assertFalse(
            frame_score(
                [frame()],
                [frame(obj="door"), frame("other"), frame(action="buy")],
                True,
            )[3]
        )

    def test_roles_and_competition(self):
        q = "Mara fixed a bike"
        a = "Mara repaired a bicycle"
        b = "June fixed a bike"
        records = {
            q: [["mara", "fix", "bike"], [frame()]],
            a: [["mara", "repair", "bicycle"], [frame()]],
            b: [["june", "fix", "bike"], [frame("june")]],
        }
        mat = {"u1": [(0, len(b), b)], "u2": [(0, len(a), a)]}
        result, checks = rank(mat, [q], records, local_frames(mat, records))
        self.assertEqual(result["lemma"], [[[1, 0]]])
        self.assertEqual(result["cautious"], [[[2, 0]]])
        self.assertEqual(result["unique"], [[[2, 0]]])
        self.assertEqual(checks, [[1, 1]])
        mat["u2"].append((100, 100 + len(a), a))
        result, checks = rank(mat, [q], records, local_frames(mat, records))
        self.assertEqual(checks, [[2, 0]])
        self.assertEqual(result["unique"], [[]])
        self.assertEqual(result["roles"][0][0], [2, 0])

    def test_empty_history(self):
        result, checks = rank({}, ["x"], {"x": [[], []]}, {})
        self.assertTrue(all(x == [[]] for x in result.values()))
        self.assertEqual(checks, [[0, 0]])


class AmbiguityTests(unittest.TestCase):
    def test_separating_columns(self):
        from role_match_boost import separate

        paths = [{1: (x, 3), 2: (y, 5)} for x, y in product("ab", repeat=2)]
        self.assertEqual(
            separate(paths, [1, 2], {"a": "ABC", "b": "ABD"}),
            (4, 1, 4, ((1, 2), (2, 2))),
        )
        with self.assertRaises(ValueError):
            separate(paths, [1, 2], {"a": "ABC", "b": "ABC"})
        self.assertEqual(
            separate(paths[:1], [1, 2], {"a": "ABC", "b": "ABD"}), (1, 1, 1, ())
        )

    def test_question_rank_cannot_open_a_new_candidate(self):
        from role_match_boost import boost

        words = ["apple orchid", "apple plum", "apple orchid"]
        mat = {f"u{i}": [(0, len(w), w)] for i, w in enumerate(words, 1)}
        out = boost(
            mat,
            ["apple orchid"],
            {w: [[], []] for w in words},
            {1: 1, 2: 3, 3: 5},
            {2: 1, 3: 2},
        )
        self.assertEqual(out["lexical"][0], [[1, 0], [3, 0]])
        self.assertEqual(out["prior"][0], [[3, 0], [1, 0]])
        self.assertEqual(out["near"][0], out["prior"][0])
