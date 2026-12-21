import itertools
import json
import os
import unittest
from pathlib import Path

from colors import choose, extract
from examples import fixtures
from ownership import binding, scoped
from paging import defer, pages
from prefer import bonus, contexts


class TestOwner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ts = json.loads(Path(os.environ["EXAMPLES"]).read_text())
        cls.text = list(fixtures())

    def test_swap(self):
        for i in (0, 1, 2, 4, 5, 6, 8, 12):
            t, questions = self.text[i]
            items = extract(t, self.ts[str(i)], scoped)
            self.assertTrue(all(x["decision"] is None for x in items))
            for subject, key in questions:
                self.assertEqual(choose(t, subject, items, "argument"), {key})
        t, qs = self.text[0]
        original = extract(t, self.ts["0"], binding)
        self.assertNotEqual(choose(t, qs[0][0], original, "argument"), {qs[0][1]})

    def test_uncertain(self):
        for i in range(24, 28):
            text, [(subject, _)] = self.text[i]
            self.assertFalse(
                choose(
                    text, subject, extract(text, self.ts[str(i)], scoped), "argument"
                )
            )

    def test_ambiguity(self):
        text, qs = self.text[19]
        self.assertEqual(text, "Mara's bicycle is blue and Mara's car green.")
        items = extract(text, self.ts["19"], scoped)
        for subject, _ in qs:
            self.assertEqual(
                choose(text, subject, items, "argument"), {"blue", "green"}
            )

    def test_crossing(self):
        ts = self.ts["0"]
        self.assertEqual(scoped(ts, 10, 28, 56), ([], ["crossing"]))
        spans, _ = scoped(ts, 10, 28, 32)
        self.assertTrue(spans)
        self.assertTrue(all(a >= 10 and b <= 28 for a, b, *_ in spans))

    def test_seal(self):
        doc = "Mara paid 12"
        t = {
            "Source": "u1",
            "Lo": 10,
            "Hi": 12,
            "Unit": "dollar",
            "Value": "12",
            "Spans": [[0, 4, "mara", "nsubj"]],
        }
        x = ["u1", 10, 12, "dollar", "12", [], 0, 0, 0, len(doc), "12"]
        self.assertEqual(contexts(x, t, doc)[1], {"mara"})
        with self.assertRaises(AssertionError):
            contexts(x, {**t, "Source": "u3"}, doc)

    def test_cursor(self):
        for keys in itertools.product(range(3), repeat=5):
            seq = [4, 3, 1, 0, 2]
            order = defer(seq, keys)
            self.assertCountEqual(seq, order)
            self.assertEqual(
                [keys[i] for i in order[: len(set(keys))]],
                list(dict.fromkeys(keys[i] for i in seq)),
            )
        self.assertEqual([pages(i, 96) for i in (1, 96, 97, 192, 193)], [1, 1, 2, 2, 3])

    def test_priority(self):
        keys = {"mara", "bike", "car"}
        self.assertEqual(bonus(keys, keys), 2)
        self.assertEqual(bonus(keys, {"car"}), 1)
        self.assertEqual(bonus(keys, {"green"}), 0)
