"""Constructed contrasts for phrase and choice rules."""

import unittest

from comparable import EMPTY, compare, details, joint, signature, supports, verify, veto
from comparable_luna import FIELDS, validate
from comparable_reports import intersect, tag


def reading(text, **code):
    return signature(text.split(), {"actor": [1], "action": [2], "theme": [3], **code})


class ComparableTest(unittest.TestCase):
    def test_pointers(self):
        words = ["I", "fixed", "my", "bike", "on", "TARGET"]
        fields = {k: [] for k in FIELDS}
        for bad in (0, 6, 7, True, -1):
            with self.assertRaises(AssertionError):
                validate("source", words, {"a": fields | {"theme": [bad]}})
        for bad in ([4, 3], [4, 4]):
            got = signature(words, {"action": [2], "theme": bad})
            self.assertEqual(got["theme"], set())
            self.assertEqual(got["action"], "repair")

    def test_identity(self):
        q = reading("Mara repaired bike at home", place=[5])
        a = reading("She fixed bicycle")
        b = reading("Mara repaired laptop")
        c = reading("Mara fixed bike at office", place=[5])
        d = reading("Mara collected bike")
        e = reading("Mara repaired bike", theme=[], person=[3])
        cases = [compare(q, x) for x in (a, b, c, d, e)]
        self.assertEqual(
            [supports(x) for x in cases], [True, False, False, False, False]
        )
        self.assertEqual([veto(x) for x in cases], [False, False, True, False, False])
        self.assertEqual(details(cases[0])["agree"], "theme")
        verify([], cases, [])

    def test_identifiers(self):
        def case(name, kind, num):
            return reading(f"{name} closed {kind} {num}", theme=[], identifier=[3, 4])

        q = case("Mara", "case", 14)
        cases = [
            compare(q, x)
            for x in (
                case("Sasha", "case", 14),
                case("Mara", "case", 15),
                case("Mara", "unit", 15),
            )
        ]
        self.assertEqual([supports(x) for x in cases], [True, False, False])
        self.assertEqual([veto(x) for x in cases], [False, True, False])
        x = reading("Mara repaired bike first", order=[4])
        y = reading("Mara repaired bike second", order=[4])
        self.assertTrue(veto(compare(x, y)))
        verify([], cases + [compare(x, y)], [])

    def test_joint(self):
        q = reading("I fixed bike at home", place=[5])
        yes = compare(q, q)
        wrong = compare(q, reading("I fixed bike at office", place=[5]))
        a = {
            "old": 2,
            "other": 4,
            "locked": False,
            "fill": True,
            "current": wrong,
            "options": [[4, yes], [6, yes], [8, wrong]],
        }
        b = {
            "old": 4,
            "other": 2,
            "locked": False,
            "fill": False,
            "current": EMPTY,
            "options": [],
        }
        free = a | {"old": 0, "current": EMPTY}
        pairs = [
            (a, b),
            (free, b),
            (free | {"fill": False}, b),
            (a | {"locked": True}, b),
            (a | {"current": EMPTY}, b),
            (a | {"options": [[6, yes], [8, yes]]}, b),
            (a, b | {"current": wrong, "options": [[6, yes]]}),
        ]
        self.assertEqual(
            [joint(p) for p in pairs],
            [[6, 4], [6, 4], [0, 4], [2, 4], [2, 4], [0, 4], [0, 0]],
        )
        verify(pairs, [], [])

    def test_report(self):
        words = ["Two", "fragments", "AB", "12"]
        code = {"identifier": [3, 4], "starts": [1, 4], "uncertain": False}
        self.assertEqual(tag(words, code), "AB?12")
        for change in [
            {"uncertain": True},
            {"starts": [1, 2]},
            {"starts": [5, 1]},
            {"starts": []},
        ]:
            self.assertEqual(tag(words, code | change), "?????")
        checks = []
        self.assertEqual(intersect("AB?12", "AX912", checks), "A??12")
        verify([], [], checks)


if __name__ == "__main__":
    unittest.main()
