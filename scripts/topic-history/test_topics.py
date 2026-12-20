import unittest
from itertools import product

from build import layout
from reports_audit import reference
from sensitivity import bounds, combine, predict, shifts
from threads import History, fields


def parts(*xs):
    return [[0, len(x), x] for x in xs]


class Topics(unittest.TestCase):
    def test_first_previous(self):
        h = History()
        for k in ("a", "b", "c"):
            h.ingest(k, parts("bicycle repairs"))
        self.assertEqual(h.roles, {"a": ["new"], "b": ["followup"], "c": ["followup"]})
        self.assertEqual(
            [(link[1], link[3]) for link in h.links["c"]],
            [(("a", 0), "first"), (("b", 0), "previous")],
        )
        with self.assertRaises(ValueError):
            h.ingest("a", parts("something different"))

    def test_recap_and_late(self):
        h = History()
        h.ingest("a", parts("To recap, bicycle repairs"))
        self.assertFalse(h.first)
        h.ingest("b", parts("bicycle repairs in May"))
        h.ingest("c", parts("As I said, bicycle repairs in January"))
        h.ingest("d", parts("relaying bicycle repairs in January"))
        self.assertTrue(h.links["c"] and h.links["d"])
        self.assertEqual(set(h.latest.values()), {("b", 0)})
        h.ingest("e", parts("bicycle repairs in April"))
        self.assertEqual(set(h.links["e"][0][1:2]), {("b", 0)})

    def test_code(self):
        h = History()
        h.ingest("a", parts("```python", "bicycle repairs", "```", "bicycle repairs"))
        self.assertEqual(h.roles["a"], ["code", "code", "code", "new"])
        self.assertFalse(h.links)
        self.assertEqual(fields("bicycle repairs ->-> 2,5"), fields("bicycle repairs"))

    def test_relay_needs_scope(self):
        known = {"report1", "report2"}
        self.assertIsNone(reference("relaying report1 and report2", known, "relay"))
        self.assertIsNone(reference("relaying report3", known, "relay"))
        self.assertIsNone(reference("quoting report1", known, "new"))
        self.assertEqual(reference("quoting report2", known, "relay"), "report2")

    def test_missing_topics(self):
        h = History()
        h.ingest("a", parts(""))
        self.assertEqual(h.roles["a"], ["unbound"])
        self.assertFalse(h.first)

    def test_budget_and_history(self):
        bank = {
            "u1": parts("original bicycle repair"),
            "u2": parts("later bicycle repair"),
        }
        a, b = ("u2", 0), ("u1", 0)
        p, c = layout(bank, {a: 1}, [(1, (a, b), "first")], [0])
        self.assertEqual([r[0] for r in p["rows"]], ["u1", "u2"])
        self.assertEqual((c["expanded"], c["intact"]), (1, 1))
        _, small = layout(bank, {a: 1}, [(1, (a, b), "first")], [0], c["chars"] - 1)
        self.assertEqual(small["intact"], 0)

    def test_error_model(self):
        allowed = shifts([1, 2, 3])
        self.assertEqual(len(allowed), 7)
        for bad in allowed:
            self.assertIn((), [combine(bad, a) for a in allowed])
        self.assertNotIn((), [combine(((1, 2),), a) for a in allowed])
        for a, b in product(allowed, repeat=2):
            self.assertEqual(combine(a, b), combine(b, a))

    def test_no_vacuous_agreement(self):
        with self.assertRaises(ValueError):
            bounds([])
        self.assertIsNone(bounds([1, 0]))
        self.assertEqual(predict({}, [])["status"], "conflict")

    def test_consistent_but_wrong(self):
        items = {0: {"id": "a"}, 1: {"id": "b"}}
        w1 = {0: ("red", 2, 0), 1: ("blue", 3, 0)}
        w2 = {0: ("red", 1, 0), 1: ("blue", 2, 0)}
        actual = {0: ("green", 4, 0), 1: ("blue", 3, 0)}
        strict = predict(items, [w1, w2])
        self.assertEqual(strict["names"]["a"], "red")
        self.assertEqual(strict["order"]["a-b"], -1)
        wide = predict(items, [w1, w2, actual])
        self.assertIsNone(wide["order"]["a-b"])
        self.assertIsNone(wide["names"]["a"])
        self.assertEqual(wide["names"]["b"], "blue")

    def test_relaxation(self):
        from reliance import lost

        old = {"status": "conditional", "order": {"a-b": 1, "a-c": None}}
        wide = {"status": "conditional", "order": {"a-b": None, "a-c": None}}
        self.assertEqual(lost(old, wide, "order"), ["a-b"])
        with self.assertRaises(AssertionError):
            lost(wide, old, "order")
