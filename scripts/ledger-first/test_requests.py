import unittest

from request_ingest import overlay, route


class Split(unittest.TestCase):
    def test_transfer(self):
        for text, prefix in [
            (
                "I mailed the package on Tuesday, can you check delivery?",
                "I mailed the package on Tuesday",
            ),
            ("I mailed it and where is it now?", "I mailed it"),
            ("I received the bike — is it safe?", "I received the bike"),
            ("I bought a tent, please check the dimensions.", "I bought a tent"),
            (
                "Sam finished repairs on March 4, 2024, how long until May 2?",
                "Sam finished repairs on March 4, 2024",
            ),
        ]:
            role, flags, rows = next(overlay(text))
            self.assertEqual(role, "mixed", text)
            self.assertEqual([text[x["lo"] : x["hi"]] for x in rows], [prefix])
            self.assertTrue(rows[0]["occurred"])
            self.assertLessEqual(rows[0]["hi"], flags[2])

    def test_not_reports(self):
        for text in [
            "If I mailed a bike, where would it be?",
            "I mailed a bike?",
            "Did I send it, or was it Sam?",
            "I didn't mail it, can you check?",
            "I mailed it, didn't I?",
            "I mailed it, did I?",
            "I thought I mailed it, can you verify?",
            "What if I mailed it and I received it?",
            "Can you confirm I mailed it on June 5?",
            "I never mailed it, did you?",
            "Can you check delivery?",
            "I probably mailed it, can you check?",
        ]:
            self.assertEqual([r for r, _, _ in overlay(text)], ["blocked"], text)

    def test_future(self):
        text = "We plan to repair the machine by June 2, what parts are needed?"
        x = next(overlay(text))[2][0]
        self.assertTrue(x["plan"])
        self.assertFalse(x["occurred"])
        self.assertEqual((x["month"], x["day"], x["year"]), (6, 2, 0))

    def test_addressing(self):
        text = "I went home.  I picked up the part, how much was it?"
        a, b = overlay(text)
        self.assertEqual(a[0], "plain")
        self.assertEqual(b[0], "mixed")
        x = b[2][0]
        self.assertEqual(text[x["lo"] : x["hi"]], "I picked up the part")
        for bad in [(4, 3, 6, 9), (1, 5, 4, 8), (1, 5, 6, 6)]:
            self.assertEqual(route(*bad, True, True, True), "blocked")


class Selection(unittest.TestCase):
    def test_mixed_visibility(self):
        from fields_ingest import import_scope
        from fields_trial import key
        from request_trial import view

        raw = {1: "I mailed a package, can you check whether I got it back?"}
        roles = {"1": [(flags, rows) for _, flags, rows in overlay(raw[1])]}
        index = {key(x): x for x in import_scope("test", raw.items())}

        def shown(s):
            return view(
                "test", {"ids": [1], "evidence": "[Turn 1] " + s}, raw, index, roles
            )

        body = shown(raw[1])
        self.assertEqual(len(body), 1)
        self.assertEqual(body[0]["text"], "I mailed a package")
        self.assertEqual(body[0]["row"]["action"], "mail")
        self.assertEqual(shown("can you check whether I got it back?"), [])

    def test_alternative_preserves_order(self):
        from request_trial import listed

        a, b, c, d = (1, 2), (2, 3), (3, 4), (4, 5)
        self.assertEqual(listed([a, b, c], [a, b, d], []), [a, b, d])
        self.assertEqual(listed([a, b, c], [a, b], []), [a, b, c])
        self.assertEqual(listed([], [], []), [])
        self.assertEqual(listed([a], [b], []), [a, b])


class Review(unittest.TestCase):
    def test_literal_quantities(self):
        from request_review import values

        self.assertEqual(values("4 days or 1 week"), {(4, "day"), (1, "week")})
        self.assertEqual(values("3 MONTHS, repeated 3 months"), {(3, "month")})
        self.assertEqual(values("2.5 days, two weeks"), set())
