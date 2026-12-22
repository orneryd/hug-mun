import unittest

from bind_event import candidate, checkpoints, role_match
from report_events import compatible
from schedule_reads import mask


class Completion(unittest.TestCase):
    def setUp(self):
        self.plan = ("repair", "", "bike")
        self.frame = [0, 39, 5, 13, "repair", [0, 4], [18, 22], []]
        self.text = "Mara repaired the bike on May 31, 2024."
        self.fields = [(26, 38, "calendar", "2024-5-31", False)]
        self.goal = mask(["actor", "action", "date"])

    def test_anchor(self):
        self.assertEqual(len(self.text), 39)
        self.assertEqual(self.text[26:38], "May 31, 2024")
        self.assertTrue(
            candidate(
                self.text, self.frame, self.plan, self.goal, self.fields, [self.frame]
            )[0]
        )
        self.assertIsNone(
            candidate(
                self.text,
                self.frame,
                ("repair", "", "boat"),
                self.goal,
                self.fields,
                [],
            )
        )
        self.assertFalse(
            candidate(self.text, self.frame, self.plan, self.goal, [], [])[0]
        )
        self.assertFalse(
            candidate(
                self.text, self.frame, ("repair", "", ""), self.goal, self.fields, []
            )[0]
        )

    def test_roles(self):
        for x, y, v in [
            ("mara", "she", "open"),
            ("bob", "mara", "different"),
            ("mara", "mara", "yes"),
            ("bike", "", "open"),
        ]:
            self.assertEqual(role_match(x, y), v)
        for f in ["modal_cue", "negative_cue", "question"]:
            self.assertFalse(
                candidate(
                    self.text,
                    self.frame[:-1] + [[f]],
                    self.plan,
                    self.goal,
                    self.fields,
                    [],
                )[0]
            )

    def test_time(self):
        for vals in [
            [(26, 38, "calendar", "?-5-31", False)],
            [(26, 38, "calendar", "2024-5-31", True)],
        ]:
            self.assertFalse(
                candidate(self.text, self.frame, self.plan, self.goal, vals, [])[0]
            )
        self.assertFalse(
            candidate(
                self.text.replace(" on ", " by "),
                self.frame,
                self.plan,
                self.goal,
                self.fields,
                [],
            )[0]
        )
        self.assertFalse(
            candidate(
                self.text, self.frame, self.plan, self.goal, self.fields, [[23, 39, 25]]
            )[0]
        )

    def gates(self, second=7, alerts=(), plans=None, change=False):
        ids = ["a", "b"]
        docs = {k: {"content": self.text} for k in ids}
        if change:
            docs["b"]["content"] = self.text.replace("Mara", "Olin")
        return checkpoints(
            1,
            plans if plans is not None else [self.plan],
            self.goal,
            {"repair": ids},
            docs,
            {k: [self.frame] for k in ids},
            {k: self.fields for k in ids},
            {"a": 4, "b": second},
            alerts,
        )

    def test_scope(self):
        stops, _, reason = self.gates()
        self.assertEqual(
            stops, {"fields": 1, "verb": 4, "bound": 4, "cursor": 7, "clear": 7}
        )
        self.assertEqual(reason, "clear")
        self.assertEqual(self.gates(0)[2], "outside_pool")
        self.assertEqual(self.gates(0)[0]["cursor"], 0)
        self.assertEqual(self.gates(alerts=["b"])[0]["clear"], 0)
        self.assertEqual(self.gates(change=True)[2], "competing")

    def test_multiple(self):
        for plans in ([], [self.plan, self.plan]):
            self.assertEqual(self.gates(plans=plans)[0]["bound"], 0)

    def test_nontransitive(self):
        self.assertTrue(compatible("A1?", "A??"))
        self.assertTrue(compatible("A??", "A2?"))
        self.assertFalse(compatible("A1?", "A2?"))
        self.assertFalse(compatible("A??", "?2?"))
