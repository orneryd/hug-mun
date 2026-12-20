import unittest
from dataclasses import replace

import numpy as np
from linkage import Field, affinity, compare, early, fields, reserve


class Tests(unittest.TestCase):
    def setUp(self):
        self.x = Field(
            0,
            20,
            frozenset({"juno"}),
            frozenset({"bike"}),
            frozenset({"repair"}),
            frozenset({"2020"}),
            True,
        )

    def test_unknowns_cannot_bridge_conflict(self):
        x = self.x
        other = replace(x, years={"2021"})
        blank = replace(x, years=set())
        self.assertIsNone(affinity(x, other))
        self.assertGreater(affinity(x, x), affinity(x, blank))
        self.assertIsNotNone(affinity(other, blank))
        self.assertIsNone(affinity(x, replace(x, actors={"val"})))
        self.assertIsNone(affinity(x, replace(x, anchors=set())))

    def test_governing_predicate_and_alias(self):
        sentences = [
            [
                (0, 4, "juno", "PROPN", "nsubj", 1, "PERSON"),
                (5, 5, "fix", "VERB", "ROOT", 1, ""),
                (11, 7, "bicycle", "NOUN", "dobj", 1, ""),
                (19, 4, "2020", "NUM", "npadvmod", 1, "DATE"),
                (24, 4, "joel", "PROPN", "nsubj", 5, "PERSON"),
                (29, 5, "sell", "VERB", "conj", 1, ""),
                (35, 3, "van", "NOUN", "dobj", 5, ""),
                (39, 4, "2021", "NUM", "npadvmod", 5, "DATE"),
            ]
        ]
        x, y = fields(sentences)
        self.assertEqual(
            (x.actors, x.predicates, x.years), ({"juno"}, {"repair"}, {"2020"})
        )
        self.assertEqual(
            (y.actors, y.predicates, y.years), ({"joel"}, {"sell"}, {"2021"})
        )
        self.assertIsNone(compare([x], [y]))
        self.assertEqual(compare([self.x], [x, y])[1:], (0, 20, 0, 23))

    def test_reserve_preserves_source_and_best(self):
        keys = list("abcd")
        turns = dict(zip(keys, range(4), strict=True))
        m = (1.0, 1, 2, 3, 4)
        cache = {(a, b): None for a in keys for b in keys if a < b}
        cache["b", "d"] = (1.0, m)
        cache["c", "d"] = (1.5, None)
        first, plain, spans = reserve(keys, turns, cache, [["d", "a"], ["d", "c"]])
        self.assertEqual(first, [["d", "a"], ["d", "b"]])
        self.assertEqual(plain, [["d", "a"], ["d", "c"]])
        self.assertEqual(spans, [None, (1, 2, 3, 4)])
        self.assertEqual(reserve(keys, turns, cache, [["d", "a"]])[0], [["d", "a"]])

    def test_empty_and_same_turn(self):
        keys = ["a", "b"]
        terms = {k: {"bike"} for k in keys}
        vectors = {k: np.ones(2) for k in keys}
        self.assertEqual(
            early(
                keys,
                {"a": 1, "b": 1},
                {},
                [],
                keys,
                set(),
                terms,
                vectors,
                np.ones(2),
                True,
            ),
            ([], [], []),
        )
        self.assertEqual(
            early(
                keys,
                {"a": 1, "b": 2},
                {("a", "b"): None},
                [],
                keys,
                set(),
                terms,
                vectors,
                np.ones(2),
                True,
            ),
            ([], [], []),
        )
