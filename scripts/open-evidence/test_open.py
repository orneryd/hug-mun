import unittest
from itertools import combinations

from closure import Scope, indexed, named_streams


class Coverage(unittest.TestCase):
    def test_all_graphs_on_four_vertices(self):
        ids = range(4)
        edges = list(combinations(ids, 2))
        for bits in range(1 << len(edges)):
            pairs = [p for i, p in enumerate(edges) if bits & (1 << i)]
            s = Scope(ids, pairs, {}, {})
            for mask in range(16):
                expected = {k for k in ids if mask & (1 << k)}
                got, _ = s.expand(expected, [])
                for _ in ids:
                    for a, b in pairs:
                        if {a, b} & expected:
                            expected.update((a, b))
                self.assertEqual(expected, got)
                self.assertEqual(s.expand(got, []), (got, 0))

    def test_long_chain(self):
        ids = list(range(10001))
        self.assertEqual(Scope(ids, [], {}, {}).expand([0], [ids]), (set(ids), 10000))

    def test_mixed(self):
        s = Scope(
            "abcdefg", [("a", "b")], {"b": "bc", "c": "bc"}, {"c": ["d"], "d": ["c"]}
        )
        self.assertEqual(s.expand("a", ["def"]), (set("abcdef"), 5))
        self.assertEqual(s.expand("a", ["def"], ("revision",)), (set("abc"), 2))
        self.assertEqual(s.expand("a", ["def"], ("pair",)), ({"a"}, 0))
        self.assertEqual(s.expand("g", ["def"]), ({"g"}, 0))
        self.assertEqual(s.expand([], ["def"]), (set(), 0))

    def test_reject_foreign(self):
        with self.assertRaises(ValueError):
            Scope("a", [("a", "b")], {}, {})
        with self.assertRaises(ValueError):
            Scope("ab", [], {}, {"a": ["b"]})
        with self.assertRaises(ValueError):
            Scope("ab", [], {"a": "bc"}, {})
        with self.assertRaises(ValueError):
            Scope("ab", [], {"b": "ab"}, {})
        with self.assertRaises(ValueError):
            Scope("ab", [], {"a": "ab"}, {})
        s = Scope("ab", [], {}, {})
        for start, paths in [("c", []), ("a", ["ac"]), ("a", ["aba"])]:
            with self.assertRaises(ValueError):
                s.expand(start, paths)

    def test_surface(self):
        streams = indexed(
            [{"form": "green hat", "ids": "ab"}, {"form": "hat", "ids": "bc"}]
        )
        self.assertEqual(named_streams(streams, "Green   HAT?"), ["ab", "bc"])
        self.assertEqual(named_streams(streams, "green hats"), [])
