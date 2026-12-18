import unittest

from dual_graph import gate
from resolve_graph import choice, project, witness
from resolve_questions import plan, request, route, scan
from resolve_refs import rewrite


class ResolutionTest(unittest.TestCase):
    def test_choices(self):
        now = {"id": "n", "turn": 2, "offset": 3, "text": "red bike"}
        past = now | {"id": "p", "turn": 1}
        good = choice("s", "bike", now, {"A": [past]}, "A", True)
        h = good["history"][0]
        bad = [
            good | {"history": [h | p]}
            for p in [
                {"scope": "t"},
                {"topic": "other"},
                {"id": "n"},
                {"turn": 3},
                {"turn": 2, "offset": 3},
            ]
        ]
        bad.extend(
            good | p
            for p in [
                {"index": "B"},
                {"witness": False},
                {"history": []},
                {"history": [h] * 3},
            ]
        )
        bad.extend(good | {"index": k, "label": k} for k in "DRU")
        with gate("resolution") as test:
            self.assertEqual(test([good] + bad), [True] + [False] * len(bad))
        self.assertFalse(witness("I'm glad", "I'm glad"))
        self.assertTrue(witness("tag AX622", "found AX622"))

    def test_split(self):
        old = {"paths": {"T": {"report": ["3", "2", "1"]}}}
        new = project(
            old, {"3": "a", "2": "b", "1": "a"}, {"a": {"report": ["3", "1", "0"]}}
        )
        self.assertEqual(new["paths"]["T"]["report"], ["3", "1"])
        self.assertEqual(old["paths"]["T"]["report"], ["3", "2", "1"])

    def test_bind(self):
        text = 'When did I get "red bike" back?'
        with gate("questions") as t:
            for x in [
                "When did I get it back?",
                text + " RETURN 1",
                text.replace("get", "not get"),
                'What was the status of "red bike" on 2023-02-29?',
            ]:
                self.assertIsNone(plan(t, x, {"red bike": ["r"]}))
            self.assertIsNone(plan(t, text, {"red bike": ["a", "b"]}))
            self.assertIsNone(plan(t, text, {}))
            self.assertEqual(t([request(scan(text)[0], ["a"], "b")]), [[]])
            slot = "x' OR true"
            task = plan(t, text.replace("red bike", slot), {slot: [slot]})
            self.assertNotIn(slot, task["query"])
            self.assertEqual(task["keys"], [slot])
        self.assertIsNone(
            rewrite({"A": "red bike", "B": "blue bike"}, "red bike and blue bike", "A")
        )
        self.assertEqual(
            route("In what order were the trips mentioned?"), "report_order"
        )

    def test_partial_name_is_not_a_binding(self):
        items = {"A": "red bike", "B": "blue bike"}
        self.assertIsNone(rewrite(items, "I left my retired bike.", "A"))
        self.assertIsNone(rewrite(items, "I saw a red biker.", "A"))
        self.assertEqual(
            rewrite(items, "My RED BIKE.", "A"), 'When did I get "red bike" back?'
        )
