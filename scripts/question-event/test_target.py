import unittest

from target import actions, bind, buy, compare, substantive


def example(text):
    begin = text.index("repair")
    obj = text.index("bike")
    actor = text.index("Mara" if "Mara" in text else "Eli")
    return [
        [
            0,
            len(text),
            begin,
            begin + 6,
            "repair",
            [actor, text.index(" ", actor)],
            [obj, obj + 4],
            ["modal_cue"] if "plans" in text else [],
        ]
    ]


class Cases(unittest.TestCase):
    def choose(self, text, docs):
        options = {
            "repair": [a for k, t in enumerate(docs) for a in actions(k, t, example(t))]
        }
        return bind(text, example(text), options, set(range(len(docs))))[0]

    def test_actor_and_day(self):
        a = "Eli repaired the bike Monday."
        b = "Mara repaired the bike Monday."
        c = "Mara repaired the bike Tuesday."
        for rows in ([a, b, c], [c, a, b]):
            self.assertEqual(
                rows[self.choose("Did Mara repair the bike Monday?", rows)[0]], b
            )
            self.assertIsNone(self.choose("When did Mara repair the bike?", rows))
            self.assertIsNone(self.choose("Did Mara repair the bike Friday?", rows))

    def test_planned(self):
        self.assertIsNone(
            self.choose(
                "When did Mara repair the bike?", ["Mara plans to repair the bike."]
            )
        )

    def test_copy(self):
        self.assertFalse(
            substantive("> Mara repaired the bike.", "Mara repaired the bike.")
        )
        self.assertFalse(substantive("When was that?", "On Monday."))
        self.assertTrue(substantive("Monday. Correction, Tuesday.", "Monday."))

    def test_repetition(self):
        d = {
            k: {"content": v}
            for k, v in enumerate(["Mara repaired the bike.", "bike", "bike later"])
        }

        def run(rel):
            return compare(
                "Who repaired the bike?",
                d,
                {0, 1},
                {1},
                rel,
                2,
                {2},
                {1: 8, 2: 8},
                0,
                8,
                {1: 0},
                {1: 0},
            )[0]

        s = run(set())
        self.assertEqual(s["focused"], [2, 1])
        self.assertFalse(s["words_scope"] or s["event_all"])
        self.assertFalse(run({1})["focused"])

    def test_caps(self):
        for free in range(6):
            for cap in range(7):
                for credit in (True, False):
                    out = buy(
                        {0, 1},
                        {0, 1},
                        {0: 0, 1: 1},
                        {0: 10, 1: 2, 2: 5},
                        {0},
                        free,
                        cap,
                        2,
                        credit,
                    )
                    self.assertEqual(bool(out), credit and cap >= 5 and free + 2 >= 5)
                    self.assertNotIn(0, out)
